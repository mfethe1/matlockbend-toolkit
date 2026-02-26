import SwiftUI

// MARK: - Dashboard (Home Tab)

struct DashboardView: View {
    @EnvironmentObject var gatewayManager: GatewayManager
    @State private var showAddGateway = false
    @State private var editingGateway: GatewayConnection?
    
    var body: some View {
        ScrollView {
            VStack(spacing: 16) {
                // Fleet Stats
                fleetStatsBar
                
                // Gateway List (easier to manage than grid)
                Section {
                    VStack(spacing: 8) {
                        ForEach(gatewayManager.gateways) { gw in
                            GatewayCard(gateway: gw)
                                .onTapGesture {
                                    editingGateway = gw
                                }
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
        .sheet(item: $editingGateway) { gw in
            EditGatewaySheet(gatewayManager: gatewayManager, gateway: gw)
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
        HStack(spacing: 12) {
            // Status indicator
            Circle()
                .fill(statusColor)
                .frame(width: 12, height: 12)
            
            VStack(alignment: .leading, spacing: 4) {
                HStack {
                    Text(gateway.name)
                        .font(.subheadline.bold())
                        .lineLimit(1)
                    if gateway.tlsFingerprint != nil {
                        Image(systemName: "lock.fill")
                            .font(.caption2)
                            .foregroundColor(.green)
                    }
                }
                
                Text(gateway.url)
                    .font(.caption2.monospaced())
                    .foregroundColor(.secondary)
                    .lineLimit(1)
                    .truncationMode(.middle)
                
                HStack(spacing: 8) {
                    Text(gateway.status.rawValue)
                        .font(.caption)
                        .foregroundColor(gateway.status == .error ? .red : .secondary)
                    
                    if gateway.status == .paired {
                        Text("\(gateway.sessions.count) sessions")
                            .font(.caption)
                            .foregroundColor(.secondary)
                    }
                }
                
                if let error = gateway.lastError, gateway.status == .error {
                    Text(error)
                        .font(.caption2)
                        .foregroundColor(.red)
                        .lineLimit(2)
                }
            }
            
            Spacer()
            
            // Quick action button
            Button {
                if gateway.status == .error || gateway.status == .disconnected {
                    gateway.connect()
                } else {
                    gateway.disconnect()
                }
            } label: {
                Image(systemName: gateway.status == .paired ? "wifi" : "arrow.clockwise")
                    .font(.body)
                    .foregroundColor(gateway.status == .paired ? .green : .blue)
            }
            
            Image(systemName: "chevron.right")
                .font(.caption)
                .foregroundColor(.secondary)
        }
        .padding(12)
        .background(Color(.systemBackground))
        .cornerRadius(12)
        .shadow(color: .black.opacity(0.08), radius: 4, y: 2)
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

// MARK: - Edit Gateway Sheet

struct EditGatewaySheet: View {
    @ObservedObject var gatewayManager: GatewayManager
    let gateway: GatewayConnection
    @Environment(\.dismiss) var dismiss
    
    @State private var name: String
    @State private var url: String
    @State private var token: String
    @State private var showDeleteConfirm = false
    
    init(gatewayManager: GatewayManager, gateway: GatewayConnection) {
        self.gatewayManager = gatewayManager
        self.gateway = gateway
        _name = State(initialValue: gateway.name)
        _url = State(initialValue: gateway.url)
        _token = State(initialValue: gateway.token)
    }
    
    var body: some View {
        NavigationStack {
            Form {
                Section("Gateway Details") {
                    TextField("Name", text: $name)
                    
                    TextField("Host or URL", text: $url)
                        .autocorrectionDisabled()
                        .textInputAutocapitalization(.never)
                        .keyboardType(.URL)
                    
                    SecureField("Token", text: $token)
                        .autocorrectionDisabled()
                        .textInputAutocapitalization(.never)
                }
                
                Section("Status") {
                    HStack {
                        Text("Connection")
                        Spacer()
                        Text(gateway.status.rawValue)
                            .foregroundColor(gateway.status == .paired ? .green : .secondary)
                    }
                    if let error = gateway.lastError {
                        HStack {
                            Text("Last Error")
                            Spacer()
                            Text(error)
                                .font(.caption)
                                .foregroundColor(.red)
                                .lineLimit(2)
                        }
                    }
                    if gateway.status == .paired {
                        HStack {
                            Text("Sessions")
                            Spacer()
                            Text("\(gateway.sessions.count)")
                        }
                    }
                }
                
                Section {
                    Button("Reconnect") {
                        gateway.disconnect()
                        DispatchQueue.main.asyncAfter(deadline: .now() + 0.3) {
                            gateway.connect()
                        }
                    }
                    .foregroundColor(.blue)
                }
                
                Section {
                    Button("Delete Gateway", role: .destructive) {
                        showDeleteConfirm = true
                    }
                }
            }
            .navigationTitle("Edit Gateway")
            .navigationBarTitleDisplayMode(.inline)
            .toolbar {
                ToolbarItem(placement: .cancellationAction) {
                    Button("Cancel") { dismiss() }
                }
                ToolbarItem(placement: .confirmationAction) {
                    Button("Save") {
                        gatewayManager.updateGateway(gateway, name: name, url: url, token: token)
                        dismiss()
                    }
                    .disabled(url.isEmpty || token.isEmpty)
                }
            }
            .alert("Delete Gateway?", isPresented: $showDeleteConfirm) {
                Button("Delete", role: .destructive) {
                    gatewayManager.removeGateway(gateway)
                    dismiss()
                }
                Button("Cancel", role: .cancel) {}
            } message: {
                Text("This will disconnect and remove \"\(gateway.name)\" from your fleet.")
            }
        }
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
