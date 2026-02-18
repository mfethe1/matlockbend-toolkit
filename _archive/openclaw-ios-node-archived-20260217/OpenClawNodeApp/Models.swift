import Foundation

// MARK: - Unified Session (cross-gateway)

struct GatewaySession: Identifiable {
    let id: String // gatewayId:sessionKey
    let sessionKey: String
    let gatewayId: UUID
    let gatewayName: String
    let agentId: String?
    let label: String?
    let derivedTitle: String?
    let lastMessage: String?
    let lastActivityMs: Int?
    let model: String?
    let kind: String?
    let isActive: Bool
    
    static func from(_ dict: [String: Any], gatewayId: UUID, gatewayName: String) -> GatewaySession? {
        guard let key = dict["key"] as? String ?? dict["sessionKey"] as? String else { return nil }
        
        return GatewaySession(
            id: "\(gatewayId.uuidString):\(key)",
            sessionKey: key,
            gatewayId: gatewayId,
            gatewayName: gatewayName,
            agentId: dict["agentId"] as? String,
            label: dict["label"] as? String,
            derivedTitle: dict["derivedTitle"] as? String,
            lastMessage: dict["lastMessage"] as? String,
            lastActivityMs: dict["lastActivityMs"] as? Int ?? dict["updatedAtMs"] as? Int,
            model: dict["model"] as? String,
            kind: dict["kind"] as? String,
            isActive: (dict["status"] as? String) == "active" || (dict["activeRunId"] as? String) != nil
        )
    }
    
    var displayTitle: String {
        derivedTitle ?? label ?? sessionKey
    }
    
    var agentEmoji: String {
        switch agentId?.lowercased() {
        case let a where a?.contains("macklemore") == true: return "🎤"
        case let a where a?.contains("winnie") == true: return "🐻"
        case let a where a?.contains("rosie") == true: return "🤖"
        case let a where a?.contains("lenny") == true: return "🐶"
        default: return "🦞"
        }
    }
    
    var timeAgo: String {
        guard let ms = lastActivityMs else { return "unknown" }
        let seconds = (Int(Date().timeIntervalSince1970 * 1000) - ms) / 1000
        if seconds < 60 { return "\(seconds)s ago" }
        if seconds < 3600 { return "\(seconds / 60)m ago" }
        if seconds < 86400 { return "\(seconds / 3600)h ago" }
        return "\(seconds / 86400)d ago"
    }
}

// MARK: - Cron Job

struct GatewayCronJob: Identifiable {
    let id: String // gatewayId:jobId
    let jobId: String
    let gatewayId: UUID
    let gatewayName: String
    let name: String
    let enabled: Bool
    let schedule: String
    let sessionTarget: String
    let nextRunAtMs: Int?
    let lastRunAtMs: Int?
    let lastStatus: String?
    let lastError: String?
    let consecutiveErrors: Int
    
    static func from(_ dict: [String: Any], gatewayId: UUID, gatewayName: String) -> GatewayCronJob? {
        guard let jobId = dict["id"] as? String else { return nil }
        
        let state = dict["state"] as? [String: Any] ?? [:]
        let schedule = dict["schedule"] as? [String: Any] ?? [:]
        
        var scheduleStr = ""
        switch schedule["kind"] as? String {
        case "cron": scheduleStr = schedule["expr"] as? String ?? "cron"
        case "every":
            let ms = schedule["everyMs"] as? Int ?? 0
            let minutes = ms / 60000
            if minutes < 60 { scheduleStr = "every \(minutes)m" }
            else { scheduleStr = "every \(minutes / 60)h" }
        case "at": scheduleStr = "once @ \(schedule["at"] as? String ?? "?")"
        default: scheduleStr = "?"
        }
        
        return GatewayCronJob(
            id: "\(gatewayId.uuidString):\(jobId)",
            jobId: jobId,
            gatewayId: gatewayId,
            gatewayName: gatewayName,
            name: dict["name"] as? String ?? jobId,
            enabled: dict["enabled"] as? Bool ?? true,
            schedule: scheduleStr,
            sessionTarget: (dict["sessionTarget"] as? String) ?? "?",
            nextRunAtMs: state["nextRunAtMs"] as? Int,
            lastRunAtMs: state["lastRunAtMs"] as? Int,
            lastStatus: state["lastStatus"] as? String,
            lastError: state["lastError"] as? String,
            consecutiveErrors: state["consecutiveErrors"] as? Int ?? 0
        )
    }
    
    var statusEmoji: String {
        switch lastStatus {
        case "ok": return "✅"
        case "error": return "❌"
        case "skipped": return "⏭️"
        default: return "⏳"
        }
    }
    
    var nextRunTimeAgo: String {
        guard let ms = nextRunAtMs else { return "—" }
        let seconds = (ms - Int(Date().timeIntervalSince1970 * 1000)) / 1000
        if seconds < 0 { return "overdue" }
        if seconds < 60 { return "in \(seconds)s" }
        if seconds < 3600 { return "in \(seconds / 60)m" }
        return "in \(seconds / 3600)h"
    }
}

// MARK: - Presence Entry

struct PresenceEntry: Identifiable {
    let id = UUID()
    let host: String?
    let platform: String?
    let mode: String?
    let version: String?
    let lastInputSeconds: Int?
    let deviceId: String?
    let roles: [String]
    let ts: Int
    
    static func from(_ dict: [String: Any]) -> PresenceEntry? {
        PresenceEntry(
            host: dict["host"] as? String,
            platform: dict["platform"] as? String,
            mode: dict["mode"] as? String,
            version: dict["version"] as? String,
            lastInputSeconds: dict["lastInputSeconds"] as? Int,
            deviceId: dict["deviceId"] as? String,
            roles: dict["roles"] as? [String] ?? [],
            ts: dict["ts"] as? Int ?? 0
        )
    }
}

// MARK: - Activity Event

struct ActivityEvent: Identifiable {
    let id = UUID()
    let timestamp: Date
    let gatewayId: UUID
    let gatewayName: String
    let type: EventType
    let sessionKey: String
    let state: String
    let summary: String
    let rawPayload: [String: Any]
    
    enum EventType: String {
        case chat = "chat"
        case agent = "agent"
        case cron = "cron"
        case error = "error"
        case session = "session"
        
        var emoji: String {
            switch self {
            case .chat: return "💬"
            case .agent: return "🤖"
            case .cron: return "⏰"
            case .error: return "❌"
            case .session: return "📋"
            }
        }
    }
    
    var isStale: Bool {
        Date().timeIntervalSince(timestamp) > 300 // >5min
    }
}
