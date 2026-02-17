import SwiftUI

struct NodeSetupScreen: View {
    @EnvironmentObject var manager: NodeConnectionManager
    @EnvironmentObject var gatewayManager: GatewayManager
    @State private var showLogs = false
    
    var body: some View {
        NavigationStack {
            ScrollView {
                VStack(spacing: 24) {
                    statusCard
                    configSection
                    capabilitiesSection
                    connectButton
                    ConnectionDoctorView(url: manager.gatewayURL, token: manager.gatewayToken)
                    debugLogSection
                    if !manager.logs.isEmpty { logsSection }
                }
                .padding()
            }
            .navigationTitle("🦞 OpenClaw Node")
        }
    }
    
    private var statusCard: some View {
        HStack {
            Circle()
                .fill(statusColor)
                .frame(width: 12, height: 12)
            Text(manager.status.rawValue)
                .font(.headline)
            Spacer()
            Image(systemName: statusIcon)
                .font(.title2)
                .foregroundColor(statusColor)
        }
        .padding()
        .background(.ultraThinMaterial, in: RoundedRectangle(cornerRadius: 12))
    }
    
    @State private var setupCode = ""
    @State private var setupStatus = ""
    
    private var configSection: some View {
        VStack(alignment: .leading, spacing: 12) {
            // Quick setup (paste pairing URL or setup code)
            Text("Quick Setup")
                .font(.caption.weight(.semibold))
                .foregroundColor(.secondary)
            
            VStack(alignment: .leading, spacing: 4) {
                TextField("Paste pairing link or setup code", text: $setupCode)
                    .textFieldStyle(.roundedBorder)
                    .autocorrectionDisabled()
                    .textInputAutocapitalization(.never)
                    .onSubmit { applySetupCode() }
                
                HStack {
                    Button("Apply") { applySetupCode() }
                        .buttonStyle(.bordered)
                        .disabled(setupCode.isEmpty)
                    
                    Button("Paste from Clipboard") {
                        if let clip = UIPasteboard.general.string {
                            setupCode = clip
                            applySetupCode()
                        }
                    }
                    .buttonStyle(.bordered)
                    .font(.caption)
                }
                
                if !setupStatus.isEmpty {
                    Text(setupStatus)
                        .font(.caption)
                        .foregroundColor(setupStatus.contains("✅") ? .green : .red)
                }
            }
            
            Divider()
            
            // Manual configuration
            Text("Manual Configuration")
                .font(.caption.weight(.semibold))
                .foregroundColor(.secondary)
            
            VStack(alignment: .leading, spacing: 4) {
                Text("Gateway URL")
                    .font(.caption)
                    .foregroundColor(.secondary)
                TextField("hostname.tail1234.ts.net or wss://...", text: $manager.gatewayURL)
                    .textFieldStyle(.roundedBorder)
                    .autocorrectionDisabled()
                    .textInputAutocapitalization(.never)
                    .keyboardType(.URL)
                Text("Tailscale: just enter your .ts.net hostname. Port 443 + TLS auto-detected.")
                    .font(.caption2)
                    .foregroundColor(.secondary)
            }
            
            VStack(alignment: .leading, spacing: 4) {
                Text("Gateway Token")
                    .font(.caption)
                    .foregroundColor(.secondary)
                SecureField("Token (from openclaw.json)", text: $manager.gatewayToken)
                    .textFieldStyle(.roundedBorder)
                    .autocorrectionDisabled()
                    .textInputAutocapitalization(.never)
            }
            
            VStack(alignment: .leading, spacing: 4) {
                Text("Display Name")
                    .font(.caption)
                    .foregroundColor(.secondary)
                TextField("My iPhone", text: $manager.displayName)
                    .textFieldStyle(.roundedBorder)
            }
        }
    }
    
    private func applySetupCode() {
        let raw = setupCode.trimmingCharacters(in: .whitespacesAndNewlines)
        guard !raw.isEmpty else { return }
        
        DebugLog.log("Applying setup code: \(raw.prefix(60))...")
        
        // Try as openclaw:// URL
        if let url = URL(string: raw), let payload = DeepLinkHandler.parse(url) {
            let token = payload.token ?? ""
            manager.gatewayURL = payload.url
            manager.gatewayToken = token
            manager.disconnect()
            DispatchQueue.main.asyncAfter(deadline: .now() + 0.3) {
                manager.connect()
            }
            // Also register as a gateway for dashboard monitoring
            gatewayManager.addGateway(name: payload.name, url: payload.url, token: token)
            setupStatus = "✅ Applied from pairing link"
            setupCode = ""
            DebugLog.log("Setup code applied as pairing URL: \(payload.url)")
            return
        }
        
        // Try as JSON setup code (upstream compatible)
        if let payload = GatewaySetupCode.decode(raw: raw) {
            if let urlStr = payload.url {
                manager.gatewayURL = urlStr
            } else if let host = payload.host {
                let tls = payload.tls ?? true
                let port = payload.port ?? (tls ? 443 : 18789)
                manager.gatewayURL = "\(tls ? "wss" : "ws")://\(host):\(port)"
            }
            if let token = payload.token {
                manager.gatewayToken = token
            }
            manager.disconnect()
            DispatchQueue.main.asyncAfter(deadline: .now() + 0.3) {
                manager.connect()
            }
            setupStatus = "✅ Applied from setup code"
            setupCode = ""
            DebugLog.log("Setup code applied as JSON: url=\(manager.gatewayURL)")
            return
        }
        
        // Try as plain URL
        if raw.contains("://") || raw.contains(".ts.net") || raw.contains(":") {
            manager.gatewayURL = raw
            setupStatus = "⚠️ Applied as URL — enter token manually"
            setupCode = ""
            DebugLog.log("Setup code applied as plain URL: \(raw)")
            return
        }
        
        setupStatus = "❌ Couldn't parse — try a pairing link or JSON code"
        DebugLog.log("Setup code parse failed: \(raw)")
    }
    
    private var capabilitiesSection: some View {
        VStack(alignment: .leading, spacing: 8) {
            Text("Capabilities")
                .font(.caption.weight(.semibold))
                .foregroundColor(.secondary)
            
            LazyVGrid(columns: [GridItem(.adaptive(minimum: 100))], spacing: 8) {
                ForEach(manager.capabilities, id: \.self) { cap in
                    HStack(spacing: 4) {
                        Image(systemName: iconFor(cap))
                        Text(cap.capitalized)
                            .font(.caption)
                    }
                    .padding(.horizontal, 10)
                    .padding(.vertical, 6)
                    .background(.blue.opacity(0.1), in: Capsule())
                }
            }
        }
    }
    
    private var connectButton: some View {
        Button {
            if manager.status == .disconnected || manager.status == .error {
                manager.connect()
            } else {
                manager.disconnect()
            }
        } label: {
            Text(manager.status == .disconnected || manager.status == .error ? "Connect" : "Disconnect")
                .font(.headline)
                .frame(maxWidth: .infinity)
                .padding()
                .background(manager.status == .disconnected || manager.status == .error ? Color.blue : Color.red, in: RoundedRectangle(cornerRadius: 12))
                .foregroundColor(.white)
        }
    }
    
    private var debugLogSection: some View {
        VStack(alignment: .leading, spacing: 8) {
            HStack {
                Text("Connection Debug Log")
                    .font(.caption.weight(.semibold))
                    .foregroundColor(.secondary)
                Spacer()
                Button("Clear") { DebugLog.clear() }
                    .font(.caption)
                Button("Copy") {
                    UIPasteboard.general.string = DebugLog.read()
                }
                .font(.caption)
            }
            
            ScrollView {
                Text(DebugLog.read())
                    .font(.system(.caption2, design: .monospaced))
                    .foregroundColor(.primary)
                    .frame(maxWidth: .infinity, alignment: .leading)
            }
            .frame(maxHeight: 300)
            .padding(8)
            .background(Color(.systemGray6))
            .cornerRadius(8)
        }
    }
    
    private var logsSection: some View {
        VStack(alignment: .leading, spacing: 8) {
            Button { showLogs.toggle() } label: {
                HStack {
                    Text("Logs (\(manager.logs.count))")
                        .font(.caption.weight(.semibold))
                        .foregroundColor(.secondary)
                    Spacer()
                    Image(systemName: showLogs ? "chevron.up" : "chevron.down")
                        .foregroundColor(.secondary)
                }
            }
            
            if showLogs {
                ScrollView {
                    VStack(alignment: .leading, spacing: 4) {
                        ForEach(manager.logs.prefix(50)) { entry in
                            HStack(alignment: .top, spacing: 4) {
                                Text(entry.timestamp, style: .time)
                                    .font(.system(.caption2, design: .monospaced))
                                    .foregroundColor(.secondary)
                                Text(entry.message)
                                    .font(.system(.caption2, design: .monospaced))
                                    .foregroundColor(entry.isError ? .red : .primary)
                            }
                        }
                    }
                }
                .frame(maxHeight: 300)
            }
        }
    }
    
    private var statusColor: Color {
        switch manager.status {
        case .disconnected: return .gray
        case .connecting: return .orange
        case .connected: return .blue
        case .waitingApproval: return .yellow
        case .paired: return .green
        case .error: return .red
        }
    }
    
    private var statusIcon: String {
        switch manager.status {
        case .disconnected: return "wifi.slash"
        case .connecting: return "arrow.triangle.2.circlepath"
        case .connected: return "wifi"
        case .waitingApproval: return "hourglass"
        case .paired: return "checkmark.shield.fill"
        case .error: return "exclamationmark.triangle.fill"
        }
    }
    
    private func iconFor(_ capability: String) -> String {
        switch capability {
        case "camera": return "camera.fill"
        case "location": return "location.fill"
        case "contacts": return "person.crop.circle.fill"
        case "shortcuts": return "command"
        case "device": return "iphone"
        case "health": return "heart.fill"
        default: return "gearshape.fill"
        }
    }
}

#Preview {
    NodeSetupScreen()
        .environmentObject(NodeConnectionManager())
}
