import Foundation
import os

/// Persists an array of saved gateways.
/// Metadata lives in UserDefaults; tokens stay in Keychain (via GatewaySettingsStore).
enum GatewayListStore {
    private static let defaultsKey = "gateway.savedList"
    private static let activeIDKey = "gateway.savedList.activeID"
    private static let logger = Logger(subsystem: "ai.openclaw.ios", category: "GatewayListStore")

    // MARK: - List CRUD

    static func loadAll() -> [SavedGateway] {
        guard let data = UserDefaults.standard.data(forKey: self.defaultsKey) else { return [] }
        do {
            return try JSONDecoder().decode([SavedGateway].self, from: data)
        } catch {
            self.logger.error("Failed to decode saved gateways: \(error.localizedDescription, privacy: .public)")
            return []
        }
    }

    static func saveAll(_ gateways: [SavedGateway]) {
        do {
            let data = try JSONEncoder().encode(gateways)
            UserDefaults.standard.set(data, forKey: self.defaultsKey)
        } catch {
            self.logger.error("Failed to encode saved gateways: \(error.localizedDescription, privacy: .public)")
        }
    }

    /// Add or update a gateway. If one with the same stableID exists, update it; otherwise append.
    @discardableResult
    static func upsert(_ gateway: SavedGateway) -> SavedGateway {
        var list = self.loadAll()
        if let idx = list.firstIndex(where: { $0.stableID == gateway.stableID }) {
            // Preserve the original id and createdAt, update the rest.
            let existing = list[idx]
            let updated = SavedGateway(
                id: existing.id,
                stableID: gateway.stableID,
                displayName: gateway.displayName,
                host: gateway.host,
                port: gateway.port,
                useTLS: gateway.useTLS,
                createdAt: existing.createdAt,
                autoSaved: gateway.autoSaved
            )
            list[idx] = updated
            self.saveAll(list)
            return updated
        } else {
            list.append(gateway)
            self.saveAll(list)
            return gateway
        }
    }

    static func delete(stableID: String) {
        var list = self.loadAll()
        list.removeAll { $0.stableID == stableID }
        self.saveAll(list)
        // Also clean up the token from Keychain.
        GatewaySettingsStore.deleteGatewayCredentials(instanceId: stableID)
    }

    static func find(stableID: String) -> SavedGateway? {
        self.loadAll().first { $0.stableID == stableID }
    }

    // MARK: - Active gateway tracking

    static func loadActiveID() -> String? {
        UserDefaults.standard.string(forKey: self.activeIDKey)?
            .trimmingCharacters(in: .whitespacesAndNewlines)
    }

    static func saveActiveID(_ stableID: String?) {
        if let id = stableID?.trimmingCharacters(in: .whitespacesAndNewlines), !id.isEmpty {
            UserDefaults.standard.set(id, forKey: self.activeIDKey)
        } else {
            UserDefaults.standard.removeObject(forKey: self.activeIDKey)
        }
    }

    // MARK: - Auto-save from pairing

    /// Call after a successful pairing/connection to auto-save the gateway.
    static func autoSaveFromConnection(
        stableID: String,
        displayName: String,
        host: String,
        port: Int,
        useTLS: Bool
    ) {
        let gateway = SavedGateway(
            stableID: stableID,
            displayName: displayName,
            host: host,
            port: port,
            useTLS: useTLS,
            autoSaved: true
        )
        let saved = self.upsert(gateway)
        self.saveActiveID(saved.stableID)
        self.logger.info("Auto-saved gateway '\(displayName, privacy: .public)' stableID=\(stableID, privacy: .public)")
    }
}
