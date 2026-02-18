#if os(iOS)
import SwiftUI

/// Main setup/status view for the OpenClaw iOS Node.
/// Shows connection status, paired capabilities, and QR pairing.
public struct NodeSetupView: View {
    @StateObject private var connection = NodeConnection()
    @State private var gatewayURL = ""
    @State private var pairingToken = ""
    @State private var showScanner = false
    
    public init() {}
    
    public var body: some View {
        NavigationView {
            List {
                // Status Section
                Section("Connection") {
                    HStack {
                        Circle()
                            .fill(statusColor)
                            .frame(width: 12, height: 12)
                        Text(connection.state.rawValue.capitalized)
                            .font(.headline)
                    }
                    
                    if let error = connection.lastError {
                        Text(error)
                            .font(.caption)
                            .foregroundColor(.red)
                    }
                }
                
                // Pairing Section
                Section("Gateway") {
                    TextField("Gateway URL", text: $gatewayURL)
                        .textInputAutocapitalization(.never)
                        .keyboardType(.URL)
                    
                    SecureField("Pairing Token", text: $pairingToken)
                    
                    Button("Scan QR Code") {
                        showScanner = true
                    }
                    
                    if connection.state == .disconnected {
                        Button("Connect") {
                            guard let url = URL(string: gatewayURL) else { return }
                            connection.connect(gatewayURL: url, token: pairingToken)
                        }
                        .disabled(gatewayURL.isEmpty || pairingToken.isEmpty)
                    } else {
                        Button("Disconnect", role: .destructive) {
                            connection.disconnect()
                        }
                    }
                }
                
                // Capabilities Section
                Section("Capabilities") {
                    CapabilityRow(name: "Camera", icon: "camera.fill", enabled: true)
                    CapabilityRow(name: "Location", icon: "location.fill", enabled: true)
                    CapabilityRow(name: "Contacts", icon: "person.crop.circle.fill", enabled: true)
                    CapabilityRow(name: "Shortcuts", icon: "bolt.fill", enabled: true)
                    CapabilityRow(name: "Device Info", icon: "iphone", enabled: true)
                    CapabilityRow(name: "Clipboard", icon: "doc.on.clipboard.fill", enabled: true)
                }
                
                // About Section  
                Section("About") {
                    HStack {
                        Text("Version")
                        Spacer()
                        Text("1.0.0").foregroundColor(.secondary)
                    }
                    HStack {
                        Text("Node ID")
                        Spacer()
                        Text(UserDefaults.standard.string(forKey: "com.openclaw.node.id") ?? "—")
                            .font(.caption)
                            .foregroundColor(.secondary)
                    }
                }
            }
            .navigationTitle("🦞 OpenClaw Node")
            .onAppear {
                registerCapabilities()
            }
        }
    }
    
    private var statusColor: Color {
        switch connection.state {
        case .disconnected: return .red
        case .connecting: return .yellow
        case .connected: return .orange
        case .paired: return .green
        }
    }
    
    private func registerCapabilities() {
        connection.register(capability: "camera", handler: CameraCapability())
        connection.register(capability: "location", handler: LocationCapability())
        connection.register(capability: "contacts", handler: ContactsCapability())
        connection.register(capability: "shortcuts", handler: ShortcutsCapability())
        connection.register(capability: "device", handler: DeviceCapability())
    }
}

struct CapabilityRow: View {
    let name: String
    let icon: String
    let enabled: Bool
    
    var body: some View {
        HStack {
            Image(systemName: icon)
                .foregroundColor(enabled ? .blue : .gray)
                .frame(width: 24)
            Text(name)
            Spacer()
            Image(systemName: enabled ? "checkmark.circle.fill" : "xmark.circle")
                .foregroundColor(enabled ? .green : .gray)
        }
    }
}
#endif
