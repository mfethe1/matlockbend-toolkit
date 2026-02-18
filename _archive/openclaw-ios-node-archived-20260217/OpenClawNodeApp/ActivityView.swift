import SwiftUI

struct ActivityView: View {
    @EnvironmentObject var manager: NodeConnectionManager
    
    var body: some View {
        List {
            // Connection Status
            Section("Status") {
                HStack {
                    Circle()
                        .fill(statusColor)
                        .frame(width: 10, height: 10)
                    Text(manager.status.rawValue)
                        .font(.subheadline)
                    Spacer()
                    if manager.status == .paired {
                        Text("Online")
                            .font(.caption)
                            .foregroundColor(.green)
                            .padding(.horizontal, 8)
                            .padding(.vertical, 2)
                            .background(.green.opacity(0.1), in: Capsule())
                    }
                }
                
                HStack {
                    Text("Device ID")
                        .font(.caption)
                        .foregroundColor(.secondary)
                    Spacer()
                    Text(manager.deviceIdentity.deviceId.prefix(12) + "...")
                        .font(.system(.caption, design: .monospaced))
                        .foregroundColor(.secondary)
                }
            }
            
            // Capabilities
            Section("Capabilities") {
                ForEach(manager.capabilities, id: \.self) { cap in
                    HStack {
                        Image(systemName: iconFor(cap))
                            .foregroundColor(.blue)
                            .frame(width: 24)
                        Text(cap.capitalized)
                        Spacer()
                        Image(systemName: "checkmark.circle.fill")
                            .foregroundColor(.green)
                    }
                }
            }
            
            // Recent Activity Log
            Section("Recent Activity") {
                if manager.logs.isEmpty {
                    Text("No activity yet")
                        .foregroundColor(.secondary)
                        .font(.subheadline)
                } else {
                    ForEach(manager.logs.prefix(30)) { entry in
                        HStack(alignment: .top, spacing: 8) {
                            Text(entry.timestamp, style: .time)
                                .font(.system(.caption2, design: .monospaced))
                                .foregroundColor(.secondary)
                                .frame(width: 65, alignment: .leading)
                            Text(entry.message)
                                .font(.caption)
                                .foregroundColor(entry.isError ? .red : .primary)
                                .lineLimit(3)
                        }
                    }
                }
            }
        }
        .navigationTitle("Activity")
        .refreshable {
            // Pull to refresh — could re-fetch node status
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
    NavigationStack {
        ActivityView()
            .environmentObject(NodeConnectionManager())
    }
}
