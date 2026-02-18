import Foundation

/// A gateway connection saved by the user for quick switching.
struct SavedGateway: Identifiable, Codable, Sendable, Equatable {
    /// Persistent identity for this saved entry (not the gateway's own stableID).
    let id: String
    /// The gateway's stableID used to look up tokens in Keychain.
    let stableID: String
    /// User-facing label (defaults to host or server name).
    var displayName: String
    /// Connection details.
    let host: String
    let port: Int
    let useTLS: Bool
    /// When this entry was first saved.
    let createdAt: Date
    /// Whether this was auto-saved from a successful pairing.
    var autoSaved: Bool

    init(
        id: String = UUID().uuidString,
        stableID: String,
        displayName: String,
        host: String,
        port: Int,
        useTLS: Bool,
        createdAt: Date = Date(),
        autoSaved: Bool = false
    ) {
        self.id = id
        self.stableID = stableID
        self.displayName = displayName
        self.host = host
        self.port = port
        self.useTLS = useTLS
        self.createdAt = createdAt
        self.autoSaved = autoSaved
    }
}
