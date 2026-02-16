import SwiftUI

struct NodeSetupScreen: View {
    @EnvironmentObject var manager: NodeConnectionManager
    @State private var showLogs = false
    
    var body: some View {
        NavigationStack {
            ScrollView {
                VStack(spacing: 24) {
                    statusCard
                    configSection
                    capabilitiesSection
                    connectButton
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
    
    private var configSection: some View {
        VStack(alignment: .leading, spacing: 12) {
            Text("Gateway Configuration")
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
