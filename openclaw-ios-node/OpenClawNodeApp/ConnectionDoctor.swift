import Foundation
import SwiftUI

// MARK: - Connection Doctor
// Probes each layer (DNS → TCP/TLS → WebSocket → Protocol) to pinpoint failures

struct DiagnosticStep: Identifiable {
    let id = UUID()
    let name: String
    let status: StepStatus
    let details: String
    
    enum StepStatus {
        case pending, running, success, failure
        var icon: String {
            switch self {
            case .pending: return "circle"
            case .running: return "arrow.triangle.2.circlepath"
            case .success: return "checkmark.circle.fill"
            case .failure: return "xmark.circle.fill"
            }
        }
        var color: SwiftUI.Color {
            switch self {
            case .pending: return .gray
            case .running: return .orange
            case .success: return .green
            case .failure: return .red
            }
        }
    }
}

@MainActor
class ConnectionDoctor: ObservableObject {
    @Published var steps: [DiagnosticStep] = []
    @Published var isRunning = false
    @Published var summary = ""
    
    func run(urlString: String, token: String) {
        guard let wsURL = GatewayConnection.normalizeURL(urlString) else {
            steps = [DiagnosticStep(name: "URL Parse", status: .failure, details: "Can't parse: \(urlString)")]
            summary = "❌ Invalid URL"
            return
        }
        
        isRunning = true
        steps = []
        summary = "Running diagnostics..."
        
        // Step 0: URL normalization
        addStep("URL Normalized", .success, wsURL.absoluteString)
        
        let host = wsURL.host ?? "unknown"
        let port = wsURL.port ?? 443
        
        Task {
            // Step 1: HTTP/TLS probe
            await probeHTTPS(host: host, port: port)
            
            // Step 2: WebSocket connect
            await probeWebSocket(url: wsURL)
            
            // Step 3: Protocol handshake (look for connect.challenge)
            await probeProtocol(url: wsURL, token: token)
            
            let failed = steps.contains { $0.status == .failure }
            summary = failed ? "❌ Connection Failed — check details above" : "✅ All checks passed!"
            isRunning = false
        }
    }
    
    private func addStep(_ name: String, _ status: DiagnosticStep.StepStatus, _ details: String) {
        steps.append(DiagnosticStep(name: name, status: status, details: details))
    }
    
    private func updateLastStep(_ status: DiagnosticStep.StepStatus, _ details: String) {
        guard !steps.isEmpty else { return }
        let last = steps.removeLast()
        steps.append(DiagnosticStep(name: last.name, status: status, details: details))
    }
    
    // MARK: - HTTPS Probe (tests DNS + TCP + TLS)
    
    private func probeHTTPS(host: String, port: Int) async {
        addStep("HTTPS Probe", .running, "Connecting to \(host):\(port)...")
        
        let urlStr = "https://\(host):\(port)/"
        guard let url = URL(string: urlStr) else {
            updateLastStep(.failure, "Bad URL: \(urlStr)")
            return
        }
        
        let result = await withCheckedContinuation { (cont: CheckedContinuation<(Bool, String), Never>) in
            var request = URLRequest(url: url)
            request.httpMethod = "HEAD"
            request.timeoutInterval = 10
            
            let config = URLSessionConfiguration.ephemeral
            config.timeoutIntervalForRequest = 10
            config.timeoutIntervalForResource = 10
            let delegate = AcceptAllTLSDelegate()
            let session = URLSession(configuration: config, delegate: delegate, delegateQueue: nil)
            
            let task = session.dataTask(with: request) { _, response, error in
                session.invalidateAndCancel()
                if let error = error {
                    let nsErr = error as NSError
                    var detail = error.localizedDescription
                    // Add helpful context for common errors
                    if nsErr.code == -1003 { detail += " (DNS lookup failed — is Tailscale connected?)" }
                    if nsErr.code == -1001 { detail += " (Timeout — host unreachable)" }
                    if nsErr.code == -1200 { detail += " (TLS handshake failed)" }
                    if nsErr.code == -1004 { detail += " (Can't connect — port closed or firewall)" }
                    cont.resume(returning: (false, detail))
                    return
                }
                if let http = response as? HTTPURLResponse {
                    cont.resume(returning: (true, "HTTP \(http.statusCode) — server reachable"))
                } else {
                    cont.resume(returning: (true, "Got response (non-HTTP)"))
                }
            }
            task.resume()
        }
        
        updateLastStep(result.0 ? .success : .failure, result.1)
    }
    
    // MARK: - WebSocket Probe
    
    private func probeWebSocket(url: URL) async {
        addStep("WebSocket Upgrade", .running, "Attempting WS upgrade...")
        
        let result = await withCheckedContinuation { (cont: CheckedContinuation<(Bool, String), Never>) in
            let config = URLSessionConfiguration.ephemeral
            config.timeoutIntervalForRequest = 10
            let delegate = AcceptAllTLSDelegate()
            let session = URLSession(configuration: config, delegate: delegate, delegateQueue: nil)
            let task = session.webSocketTask(with: url)
            task.resume()
            
            var didResume = false
            
            // Try to receive a message (the gateway sends connect.challenge immediately)
            task.receive { result in
                guard !didResume else { return }
                didResume = true
                switch result {
                case .success(let msg):
                    switch msg {
                    case .string(let text):
                        cont.resume(returning: (true, "Received: \(text.prefix(100))"))
                    case .data(let data):
                        cont.resume(returning: (true, "Received \(data.count) bytes"))
                    @unknown default:
                        cont.resume(returning: (true, "Received unknown message type"))
                    }
                case .failure(let error):
                    cont.resume(returning: (false, "WS Error: \(error.localizedDescription)"))
                }
                task.cancel(with: .goingAway, reason: nil)
                session.invalidateAndCancel()
            }
            
            // Timeout
            DispatchQueue.global().asyncAfter(deadline: .now() + 10) {
                guard !didResume else { return }
                didResume = true
                cont.resume(returning: (false, "Timeout — no response in 10s"))
                task.cancel(with: .goingAway, reason: nil)
                session.invalidateAndCancel()
            }
        }
        
        updateLastStep(result.0 ? .success : .failure, result.1)
    }
    
    // MARK: - Protocol Probe (check for OpenClaw challenge)
    
    private func probeProtocol(url: URL, token: String) async {
        // Only run if WebSocket succeeded
        guard steps.last?.status == .success else {
            addStep("Protocol Check", .failure, "Skipped — WebSocket failed")
            return
        }
        
        addStep("Protocol Check", .running, "Looking for connect.challenge...")
        
        // The WebSocket probe already received the first message.
        // Check if it contained connect.challenge
        let wsStep = steps.first { $0.name == "WebSocket Upgrade" }
        if let details = wsStep?.details, details.contains("connect.challenge") {
            updateLastStep(.success, "Gateway is speaking OpenClaw protocol ✅")
        } else if let details = wsStep?.details, details.contains("Received") {
            updateLastStep(.success, "Gateway responded (may need auth)")
        } else {
            updateLastStep(.failure, "No OpenClaw protocol response detected")
        }
        
        // Step 4: Token check
        if token.isEmpty {
            addStep("Token", .failure, "No token configured — enter your gateway token")
        } else {
            addStep("Token", .success, "Token present (\(token.prefix(8))...)")
        }
    }
}

// MARK: - TLS Delegate that accepts everything (for diagnostics only)

final class AcceptAllTLSDelegate: NSObject, URLSessionDelegate, @unchecked Sendable {
    func urlSession(
        _ session: URLSession,
        didReceive challenge: URLAuthenticationChallenge,
        completionHandler: @escaping (URLSession.AuthChallengeDisposition, URLCredential?) -> Void
    ) {
        if challenge.protectionSpace.authenticationMethod == NSURLAuthenticationMethodServerTrust,
           let trust = challenge.protectionSpace.serverTrust {
            completionHandler(.useCredential, URLCredential(trust: trust))
        } else {
            completionHandler(.performDefaultHandling, nil)
        }
    }
}

// MARK: - Connection Doctor View

struct ConnectionDoctorView: View {
    @StateObject private var doctor = ConnectionDoctor()
    let url: String
    let token: String
    
    var body: some View {
        VStack(alignment: .leading, spacing: 12) {
            HStack {
                Text("Connection Doctor")
                    .font(.headline)
                Spacer()
                if doctor.isRunning {
                    ProgressView()
                        .scaleEffect(0.8)
                }
            }
            
            if !doctor.steps.isEmpty {
                ForEach(doctor.steps) { step in
                    HStack(spacing: 8) {
                        Image(systemName: step.status.icon)
                            .foregroundColor(step.status.color)
                            .frame(width: 20)
                        
                        VStack(alignment: .leading, spacing: 2) {
                            Text(step.name)
                                .font(.caption.bold())
                            Text(step.details)
                                .font(.caption2)
                                .foregroundColor(.secondary)
                                .lineLimit(3)
                        }
                    }
                }
                
                if !doctor.summary.isEmpty {
                    Text(doctor.summary)
                        .font(.subheadline.bold())
                        .padding(.top, 4)
                }
            }
            
            Button {
                doctor.run(urlString: url, token: token)
            } label: {
                HStack {
                    Image(systemName: "stethoscope")
                    Text(doctor.isRunning ? "Running..." : "Test Connection")
                }
                .frame(maxWidth: .infinity)
                .padding(.vertical, 8)
            }
            .buttonStyle(.borderedProminent)
            .disabled(doctor.isRunning || url.isEmpty)
        }
        .padding()
        .background(Color(.systemGray6))
        .cornerRadius(12)
    }
}
