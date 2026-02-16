import SwiftUI

// MARK: - Dashboard (Home Tab)

struct DashboardView: View {
    @EnvironmentObject var gatewayManager: GatewayManager
    @State private var showAddGateway = false
    
    var body: some View {
        ScrollView {
            VStack(spacing: 16) {
                // Fleet Stats
                fleetStatsBar
                
                // Gateway Grid
                Section {
                    LazyVGrid(columns: [
                        GridItem(.flexible(), spacing: 12),
                        GridItem(.flexible(), spacing: 12)
                    ], spacing: 12) {
                        ForEach(gatewayManager.gateways) { gw in
                            GatewayCard(gateway: gw)
                        }
                        
                        // Add gateway button
                        AddGatewayCard()
                            .onTapGesture { showAddGateway = true }
                    }
                } header: {
                    HStack {
                        Text("Gateways")
                            .font(.headline)
                        Spacer()
                        Text("\(gatewayManager.connectedCount)/\(gatewayManager.gateways.count) connected")
                            .font(.caption)
                            .foregroundColor(.secondary)
                    }
                    .padding(.horizontal)
                }
                
                // Active Sessions
                if !gatewayManager.allSessions.isEmpty {
                    Section {
                        ForEach(gatewayManager.allSessions.prefix(10)) { session in
                            SessionRow(session: session)
                        }
                    } header: {
                        HStack {
                            Text("Active Sessions")
                                .font(.headline)
                            Spacer()
                            Text("\(gatewayManager.totalActiveSessions) total")
                                .font(.caption)
                                .foregroundColor(.secondary)
                        }
                        .padding(.horizontal)
                    }
                }
                
                // Live Activity Feed
                if !gatewayManager.activityFeed.isEmpty {
                    Section {
                        ForEach(gatewayManager.activityFeed.prefix(20)) { event in
                            ActivityRow(event: event)
                        }
                    } header: {
                        HStack {
                            Text("Live Activity")
                                .font(.headline)
                            Spacer()
                        }
                        .padding(.horizontal)
                    }
                }
            }
            .padding()
        }
        .refreshable {
            gatewayManager.refreshAll()
        }
        .navigationTitle("Talon")
        .sheet(isPresented: $showAddGateway) {
            AddGatewaySheet(gatewayManager: gatewayManager)
        }
    }
    
    private var fleetStatsBar: some View {
        HStack(spacing: 20) {
            StatBadge(
                icon: "server.rack",
                value: "\(gatewayManager.connectedCount)",
                label: "Gateways"
            )
            StatBadge(
                icon: "bubble.left.and.bubble.right",
                value: "\(gatewayManager.totalActiveSessions)",
                label: "Sessions"
            )
            StatBadge(
                icon: "clock",
                value: "\(gatewayManager.activityFeed.count)",
                label: "Events"
            )
        }
        .padding()
        .background(Color(.systemGray6))
        .cornerRadius(12)
    }
}

// MARK: - Gateway Card

struct GatewayCard: View {
    @ObservedObject var gateway: GatewayConnection
    
    var body: some View {
        VStack(alignment: .leading, spacing: 8) {
            HStack {
                Circle()
                    .fill(statusColor)
                    .frame(width: 10, height: 10)
                Text(gateway.name)
                    .font(.subheadline.bold())
                    .lineLimit(1)
            }
            
            HStack(spacing: 4) {
                Text(gateway.status.rawValue)
                    .font(.caption)
                    .foregroundColor(.secondary)
                if gateway.tlsFingerprint != nil {
                    Image(systemName: "lock.fill")
                        .font(.caption2)
                        .foregroundColor(.green)
                }
            }
            
            if let error = gateway.lastError, gateway.status == .error {
                Text(error)
                    .font(.caption2)
                    .foregroundColor(.red)
                    .lineLimit(2)
            }
            
            HStack {
                Label("\(gateway.sessions.count)", systemImage: "bubble.left")
                    .font(.caption2)
                Spacer()
                if let refresh = gateway.lastRefresh {
                    Text(refresh, style: .relative)
                        .font(.caption2)
                        .foregroundColor(.secondary)
                }
            }
        }
        .padding(12)
        .background(Color(.systemBackground))
        .cornerRadius(12)
        .shadow(color: .black.opacity(0.08), radius: 4, y: 2)
        .contextMenu {
            if gateway.status == .error || gateway.status == .disconnected {
                Button("Reconnect") { gateway.connect() }
            } else {
                Button("Disconnect") { gateway.disconnect() }
            }
            Button("Refresh") {
                Task { try? await gateway.refreshAll() }
            }
        }
    }
    
    private var statusColor: Color {
        switch gateway.status {
        case .paired: return .green
        case .connecting, .connected: return .yellow
        case .disconnected: return .gray
        case .error: return .red
        }
    }
}

struct AddGatewayCard: View {
    var body: some View {
        VStack {
            Image(systemName: "plus.circle.fill")
                .font(.title)
                .foregroundColor(.blue)
            Text("Add Gateway")
                .font(.caption)
                .foregroundColor(.secondary)
        }
        .frame(maxWidth: .infinity, minHeight: 80)
        .background(Color(.systemGray6))
        .cornerRadius(12)
        .overlay(
            RoundedRectangle(cornerRadius: 12)
                .stroke(style: StrokeStyle(lineWidth: 1, dash: [5]))
                .foregroundColor(.gray.opacity(0.3))
        )
    }
}

// MARK: - Session Row

struct SessionRow: View {
    let session: GatewaySession
    
    var body: some View {
        HStack(spacing: 12) {
            Text(session.agentEmoji)
                .font(.title2)
            
            VStack(alignment: .leading, spacing: 2) {
                HStack {
                    Text(session.displayTitle)
                        .font(.subheadline.bold())
                        .lineLimit(1)
                    
                    if session.isActive {
                        Circle()
                            .fill(.green)
                            .frame(width: 6, height: 6)
                    }
                }
                
                if let msg = session.lastMessage {
                    Text(msg)
                        .font(.caption)
                        .foregroundColor(.secondary)
                        .lineLimit(1)
                }
            }
            
            Spacer()
            
            VStack(alignment: .trailing, spacing: 2) {
                Text(session.gatewayName)
                    .font(.caption2)
                    .padding(.horizontal, 6)
                    .padding(.vertical, 2)
                    .background(Color(.systemGray5))
                    .cornerRadius(4)
                
                Text(session.timeAgo)
                    .font(.caption2)
                    .foregroundColor(.secondary)
            }
        }
        .padding(.horizontal)
        .padding(.vertical, 8)
    }
}

// MARK: - Activity Row

struct ActivityRow: View {
    let event: ActivityEvent
    
    var body: some View {
        HStack(spacing: 8) {
            Text(event.type.emoji)
            
            VStack(alignment: .leading, spacing: 1) {
                HStack {
                    Text(event.gatewayName)
                        .font(.caption2.bold())
                    Text("•")
                        .font(.caption2)
                        .foregroundColor(.secondary)
                    Text(event.sessionKey.prefix(20))
                        .font(.caption2)
                        .foregroundColor(.secondary)
                }
                
                if !event.summary.isEmpty {
                    Text(event.summary)
                        .font(.caption)
                        .lineLimit(1)
                }
            }
            
            Spacer()
            
            Text(event.timestamp, style: .time)
                .font(.caption2)
                .foregroundColor(event.isStale ? .red : .secondary)
        }
        .padding(.horizontal)
        .padding(.vertical, 4)
        .opacity(event.isStale ? 0.5 : 1.0)
    }
}

// MARK: - Stat Badge

struct StatBadge: View {
    let icon: String
    let value: String
    let label: String
    
    var body: some View {
        VStack(spacing: 4) {
            Image(systemName: icon)
                .font(.caption)
                .foregroundColor(.blue)
            Text(value)
                .font(.title2.bold())
            Text(label)
                .font(.caption2)
                .foregroundColor(.secondary)
        }
        .frame(maxWidth: .infinity)
    }
}

// MARK: - Add Gateway Sheet

struct AddGatewaySheet: View {
    @ObservedObject var gatewayManager: GatewayManager
    @Environment(\.dismiss) var dismiss
    
    @State private var name = ""
    @State private var url = ""
    @State private var token = ""
    
    var body: some View {
        NavigationStack {
            Form {
                Section("Gateway Details") {
                    TextField("Name (e.g. Mac mini)", text: $name)
                    
                    TextField("Host or URL", text: $url)
                        .autocorrectionDisabled()
                        .textInputAutocapitalization(.never)
                        .keyboardType(.URL)
                    
                    SecureField("Token", text: $token)
                        .autocorrectionDisabled()
                        .textInputAutocapitalization(.never)
                }
                
                Section {
                    Text("**Tailscale:** Enter your .ts.net hostname (e.g. `my-mac.tail1234.ts.net`). TLS and port 443 are auto-configured.")
                        .font(.caption)
                        .foregroundColor(.secondary)
                    
                    Text("**Local:** Enter IP:port (e.g. `192.168.1.50:18789`). Will use WSS by default.")
                        .font(.caption)
                        .foregroundColor(.secondary)
                }
            }
            .navigationTitle("Add Gateway")
            .navigationBarTitleDisplayMode(.inline)
            .toolbar {
                ToolbarItem(placement: .cancellationAction) {
                    Button("Cancel") { dismiss() }
                }
                ToolbarItem(placement: .confirmationAction) {
                    Button("Connect") {
                        gatewayManager.addGateway(name: name, url: url, token: token)
                        dismiss()
                    }
                    .disabled(url.isEmpty || token.isEmpty)
                }
            }
        }
    }
}
