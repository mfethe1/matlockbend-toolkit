import Foundation
import SwiftUI

// MARK: - Gateway Manager (Multi-Gateway Orchestrator)

class GatewayManager: ObservableObject {
    @Published var gateways: [GatewayConnection] = []
    
    private let deviceIdentity = DeviceIdentity()
    private let storageKey = "savedGateways"
    
    init() {
        loadSavedGateways()
    }
    
    // MARK: - Unified Views
    
    /// All sessions across all connected gateways, sorted by most recent activity
    var allSessions: [GatewaySession] {
        gateways.flatMap { $0.sessions }
            .sorted { ($0.lastActivityMs ?? 0) > ($1.lastActivityMs ?? 0) }
    }
    
    /// All cron jobs across all gateways
    var allCronJobs: [GatewayCronJob] {
        gateways.flatMap { $0.cronJobs }
            .sorted { ($0.nextRunAtMs ?? Int.max) < ($1.nextRunAtMs ?? Int.max) }
    }
    
    /// Unified activity feed across all gateways
    var activityFeed: [ActivityEvent] {
        gateways.flatMap { $0.activityEvents }
            .sorted { $0.timestamp > $1.timestamp }
    }
    
    /// Fleet-wide stats
    var connectedCount: Int {
        gateways.filter { $0.status == .paired }.count
    }
    
    var totalActiveSessions: Int {
        allSessions.count
    }
    
    // MARK: - Gateway CRUD
    
    /// Callback to wire up chat events from new gateways
    var onChatEvent: ((_ text: String, _ sessionKey: String, _ agentName: String, _ state: String) -> Void)?
    
    func addGateway(name: String, url: String, token: String) {
        // Don't add duplicates (same URL)
        let normalizedURL = GatewayConnection.normalizeURL(url)?.absoluteString ?? url
        if gateways.contains(where: { GatewayConnection.normalizeURL($0.url)?.absoluteString == normalizedURL }) {
            DebugLog.log("addGateway: skipping duplicate URL \(url)")
            return
        }
        
        DebugLog.log("addGateway: name=\(name) url=\(url) token=\(token.prefix(8))...")
        let gw = GatewayConnection(
            name: name,
            url: url,
            token: token,
            deviceIdentity: deviceIdentity
        )
        // Wire up chat callback
        gw.onChatEvent = onChatEvent
        gateways.append(gw)
        gw.connect()
        saveGateways()
    }
    
    func removeGateway(_ gateway: GatewayConnection) {
        gateway.disconnect()
        // Clean up Keychain token
        KeychainHelper.delete(key: "gw-token-\(gateway.id.uuidString)")
        gateways.removeAll { $0.id == gateway.id }
        saveGateways()
    }
    
    func updateGateway(_ gateway: GatewayConnection, name: String, url: String, token: String) {
        gateway.disconnect()
        gateway.name = name
        gateway.url = url
        gateway.token = token
        saveGateways()
        gateway.connect()
    }
    
    func connectAll() {
        for gw in gateways {
            if gw.status == .disconnected || gw.status == .error {
                gw.connect()
            }
        }
    }
    
    func disconnectAll() {
        for gw in gateways { gw.disconnect() }
    }
    
    func refreshAll() {
        let connectedGateways = gateways.filter { $0.status == .paired }
        Task {
            await withTaskGroup(of: Void.self) { group in
                for gw in connectedGateways {
                    let gateway = gw
                    group.addTask { try? await gateway.refreshAll() }
                }
            }
        }
    }
    
    // MARK: - Find gateway for a session
    
    func gateway(for gatewayId: UUID) -> GatewayConnection? {
        gateways.first { $0.id == gatewayId }
    }
    
    // MARK: - Persistence
    
    private func saveGateways() {
        // Save gateway configs (non-sensitive) to UserDefaults
        let configs = gateways.map { gw in
            ["id": gw.id.uuidString, "name": gw.name, "url": gw.url]
        }
        if let data = try? JSONSerialization.data(withJSONObject: configs) {
            UserDefaults.standard.set(data, forKey: storageKey)
        }
        // Save tokens securely in Keychain
        for gw in gateways {
            KeychainHelper.save(key: "gw-token-\(gw.id.uuidString)", value: gw.token)
        }
    }
    
    private func loadSavedGateways() {
        guard let data = UserDefaults.standard.data(forKey: storageKey),
              let configs = try? JSONSerialization.jsonObject(with: data) as? [[String: String]] else { return }
        
        for config in configs {
            guard let idStr = config["id"], let id = UUID(uuidString: idStr),
                  let name = config["name"], let url = config["url"] else { continue }
            
            // Load token from Keychain (fall back to old UserDefaults storage for migration)
            let token = KeychainHelper.load(key: "gw-token-\(idStr)") ?? config["token"] ?? ""
            guard !token.isEmpty else { continue }
            
            let gw = GatewayConnection(id: id, name: name, url: url, token: token, deviceIdentity: deviceIdentity)
            gateways.append(gw)
        }
    }
    
    func autoConnectAll() {
        for gw in gateways where !gw.url.isEmpty && !gw.token.isEmpty {
            gw.connect()
        }
    }
}
