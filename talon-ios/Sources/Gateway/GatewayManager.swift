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
    
    func addGateway(name: String, url: String, token: String) {
        let gw = GatewayConnection(
            name: name,
            url: url,
            token: token,
            deviceIdentity: deviceIdentity
        )
        gateways.append(gw)
        gw.connect()
        saveGateways()
    }
    
    func removeGateway(_ gateway: GatewayConnection) {
        gateway.disconnect()
        gateways.removeAll { $0.id == gateway.id }
        saveGateways()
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
        Task {
            await withTaskGroup(of: Void.self) { group in
                for gw in gateways where gw.status == .paired {
                    group.addTask { try? await gw.refreshAll() }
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
        let configs = gateways.map { gw in
            ["id": gw.id.uuidString, "name": gw.name, "url": gw.url, "token": gw.token]
        }
        if let data = try? JSONSerialization.data(withJSONObject: configs) {
            UserDefaults.standard.set(data, forKey: storageKey)
        }
    }
    
    private func loadSavedGateways() {
        guard let data = UserDefaults.standard.data(forKey: storageKey),
              let configs = try? JSONSerialization.jsonObject(with: data) as? [[String: String]] else { return }
        
        for config in configs {
            guard let idStr = config["id"], let id = UUID(uuidString: idStr),
                  let name = config["name"], let url = config["url"], let token = config["token"] else { continue }
            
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
