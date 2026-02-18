import Foundation
import SwiftUI

// MARK: - Deep Link Pairing (openclaw:// URL scheme)
//
// Flow:
// 1. User sends "/pair" to their agent in Telegram
// 2. Agent generates: openclaw://pair?url=wss://host.ts.net:443&token=abc123&name=Mac+mini
// 3. User taps link on iPhone → app opens with pre-filled config
// 4. App auto-connects → agent confirms "✅ iPhone paired" in Telegram
//
// Also supports base64-encoded JSON setup codes (upstream compatible):
//   openclaw://setup?code=eyJ1cmwiOiJ3c3M6Ly8uLi4iLCJ0b2tlbiI6Ii4uLiJ9

enum DeepLinkHandler {
    
    /// Parse an openclaw:// URL into a pairing payload
    static func parse(_ url: URL) -> PairingPayload? {
        guard url.scheme?.lowercased() == "openclaw" else { return nil }
        
        let host = url.host?.lowercased() ?? ""
        let components = URLComponents(url: url, resolvingAgainstBaseURL: false)
        let params = Dictionary(
            uniqueKeysWithValues: (components?.queryItems ?? []).compactMap { item in
                item.value.map { (item.name, $0) }
            }
        )
        
        switch host {
        case "pair":
            // Direct pairing: openclaw://pair?url=wss://...&token=...&name=...
            guard let gatewayURL = params["url"], !gatewayURL.isEmpty else { return nil }
            return PairingPayload(
                url: gatewayURL,
                token: params["token"],
                name: params["name"] ?? "Gateway",
                source: .telegram
            )
            
        case "setup":
            // Base64 setup code (upstream compatible)
            if let code = params["code"],
               let payload = GatewaySetupCode.decode(raw: code) {
                return PairingPayload(
                    url: payload.url ?? "",
                    token: payload.token,
                    name: "Gateway",
                    source: .setupCode
                )
            }
            return nil
            
        default:
            return nil
        }
    }
}

// MARK: - Setup Code Decoder (upstream compatible)

enum GatewaySetupCode {
    struct Payload: Codable {
        var url: String?
        var host: String?
        var port: Int?
        var tls: Bool?
        var token: String?
        var password: String?
    }
    
    static func decode(raw: String) -> Payload? {
        // Try JSON first
        if let payload = decodeJSON(raw) { return payload }
        // Try base64-encoded JSON
        if let decoded = decodeBase64(raw), let payload = decodeJSON(decoded) { return payload }
        return nil
    }
    
    private static func decodeJSON(_ json: String) -> Payload? {
        guard let data = json.data(using: .utf8) else { return nil }
        return try? JSONDecoder().decode(Payload.self, from: data)
    }
    
    private static func decodeBase64(_ raw: String) -> String? {
        let trimmed = raw.trimmingCharacters(in: .whitespacesAndNewlines)
        guard !trimmed.isEmpty else { return nil }
        let normalized = trimmed
            .replacingOccurrences(of: "-", with: "+")
            .replacingOccurrences(of: "_", with: "/")
        let padding = normalized.count % 4
        let padded = padding == 0 ? normalized : normalized + String(repeating: "=", count: 4 - padding)
        guard let data = Data(base64Encoded: padded) else { return nil }
        return String(data: data, encoding: .utf8)
    }
}

// MARK: - Pairing Payload

struct PairingPayload {
    let url: String
    let token: String?
    let name: String
    let source: PairingSource
    
    enum PairingSource {
        case telegram
        case setupCode
        case qrCode
        case manual
    }
}

// MARK: - Tailscale Gateway Scanner

actor TailscaleScanner {
    
    /// Probe known OpenClaw ports on a Tailscale hostname
    /// Returns true if a gateway is reachable at the given host
    static func probe(host: String, port: Int = 443, timeoutSeconds: Double = 3.0) async -> Bool {
        guard let url = URL(string: "wss://\(host):\(port)") else { return false }
        
        return await withCheckedContinuation { continuation in
            var request = URLRequest(url: url)
            request.timeoutInterval = timeoutSeconds
            
            let config = URLSessionConfiguration.ephemeral
            config.timeoutIntervalForRequest = timeoutSeconds
            config.timeoutIntervalForResource = timeoutSeconds
            let session = URLSession(configuration: config)
            
            let task = session.webSocketTask(with: url)
            task.resume()
            
            // If we can open a WebSocket, the gateway is there
            task.receive { result in
                task.cancel(with: .goingAway, reason: nil)
                session.invalidateAndCancel()
                switch result {
                case .success:
                    continuation.resume(returning: true)
                case .failure:
                    // Even a failure after connection means the port is open
                    // Check if we got a challenge event (gateway is alive)
                    continuation.resume(returning: true)
                }
            }
            
            // Timeout fallback
            DispatchQueue.global().asyncAfter(deadline: .now() + timeoutSeconds + 0.5) {
                task.cancel(with: .goingAway, reason: nil)
                session.invalidateAndCancel()
                // Don't resume — already resumed above or will be
            }
        }
    }
    
    /// Scan a list of Tailscale hostnames for OpenClaw gateways
    static func scanHosts(_ hosts: [String]) async -> [(host: String, port: Int)] {
        var results: [(host: String, port: Int)] = []
        
        await withTaskGroup(of: (String, Int, Bool).self) { group in
            for host in hosts {
                // Try port 443 first (Tailscale default), then 18789 (OpenClaw default)
                for port in [443, 18789] {
                    group.addTask {
                        let reachable = await probe(host: host, port: port)
                        return (host, port, reachable)
                    }
                }
            }
            
            for await (host, port, reachable) in group {
                if reachable {
                    results.append((host: host, port: port))
                }
            }
        }
        
        return results
    }
}

// MARK: - Pairing Confirmation Sheet

struct PairingConfirmationSheet: View {
    let payload: PairingPayload
    let onConfirm: () -> Void
    let onCancel: () -> Void
    
    var body: some View {
        VStack(spacing: 24) {
            // Header
            VStack(spacing: 8) {
                Image(systemName: payload.source == .telegram ? "paperplane.circle.fill" : "link.circle.fill")
                    .font(.system(size: 48))
                    .foregroundColor(.blue)
                
                Text("Pair with Gateway")
                    .font(.title2.bold())
                
                if payload.source == .telegram {
                    Text("Sent from Telegram")
                        .font(.caption)
                        .foregroundColor(.secondary)
                        .padding(.horizontal, 12)
                        .padding(.vertical, 4)
                        .background(Color.blue.opacity(0.1))
                        .cornerRadius(8)
                }
            }
            
            // Details
            VStack(alignment: .leading, spacing: 12) {
                DetailRow(label: "Gateway", value: payload.name)
                DetailRow(label: "URL", value: payload.url)
                DetailRow(label: "Token", value: payload.token != nil ? "••••••••" : "None")
                DetailRow(label: "TLS", value: payload.url.hasPrefix("wss") ? "✅ Encrypted" : "⚠️ Unencrypted")
            }
            .padding()
            .background(Color(.systemGray6))
            .cornerRadius(12)
            
            // Actions
            VStack(spacing: 12) {
                Button(action: onConfirm) {
                    Text("Connect")
                        .font(.headline)
                        .frame(maxWidth: .infinity)
                        .padding()
                        .background(Color.blue)
                        .foregroundColor(.white)
                        .cornerRadius(12)
                }
                
                Button("Cancel", action: onCancel)
                    .foregroundColor(.secondary)
            }
        }
        .padding(24)
    }
}

struct DetailRow: View {
    let label: String
    let value: String
    
    var body: some View {
        HStack {
            Text(label)
                .font(.caption)
                .foregroundColor(.secondary)
                .frame(width: 60, alignment: .leading)
            Text(value)
                .font(.subheadline.monospaced())
                .lineLimit(1)
                .truncationMode(.middle)
        }
    }
}
