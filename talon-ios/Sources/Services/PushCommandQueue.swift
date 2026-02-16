import Foundation
import UserNotifications
import UIKit

/// Async command queue that works WITH iOS instead of against it.
///
/// Architecture:
/// 1. Gateway queues commands when phone is sleeping/backgrounded
/// 2. Gateway sends APNS silent push to wake the app
/// 3. App wakes, connects, drains the command queue
/// 4. For interactive commands (camera), sends a user-visible notification
///    "Agent needs your camera — tap to allow"
/// 5. User taps → app foregrounds → executes command → returns result
///
/// This model is MORE secure (user explicitly approves sensitive actions)
/// and MORE reliable (works with iOS, not against it).
@MainActor
@Observable
final class PushCommandQueue {
    
    enum CommandUrgency {
        case background  // Can execute silently (location, contacts, health)
        case interactive // Needs user tap (camera, microphone, screen)
        case informational // Just display info (agent status, task complete)
    }
    
    struct QueuedCommand: Identifiable, Codable {
        let id: String
        let gatewayId: String
        let gatewayName: String
        let command: String
        let params: [String: String] // simplified for Codable
        let queuedAt: Date
        let expiresAt: Date?
        let urgency: String // "background", "interactive", "informational"
        
        var isExpired: Bool {
            guard let exp = expiresAt else { return false }
            return Date() > exp
        }
    }
    
    private(set) var pendingCommands: [QueuedCommand] = []
    private(set) var completedCount: Int = 0
    private(set) var lastDrainAt: Date?
    
    // MARK: - Command Classification
    
    static func urgency(for command: String) -> CommandUrgency {
        switch command {
        // Background-safe: no UI needed
        case let c where c.hasPrefix("location."): return .background
        case let c where c.hasPrefix("contacts."): return .background
        case let c where c.hasPrefix("health."): return .background
        case let c where c.hasPrefix("device."): return .background
        case let c where c.hasPrefix("reminders."): return .background
        case let c where c.hasPrefix("calendar."): return .background
        case let c where c.hasPrefix("motion."): return .background
            
        // Interactive: needs foreground + user consent
        case let c where c.hasPrefix("camera."): return .interactive
        case let c where c.hasPrefix("screen."): return .interactive
        case let c where c.hasPrefix("talk."): return .interactive
            
        // Informational
        case let c where c.hasPrefix("notify"): return .informational
        case let c where c.hasPrefix("canvas."): return .interactive
            
        default: return .background
        }
    }
    
    // MARK: - APNS Handler
    
    /// Called when a silent push arrives (even in background)
    /// iOS gives us ~30 seconds to execute
    func handleSilentPush(userInfo: [AnyHashable: Any], completion: @escaping (UIBackgroundFetchResult) -> Void) {
        guard let gatewayId = userInfo["gatewayId"] as? String,
              let command = userInfo["command"] as? String else {
            completion(.noData)
            return
        }
        
        let urgency = Self.urgency(for: command)
        
        switch urgency {
        case .background:
            // Execute immediately in our 30s window
            // The GatewayConnection will handle actual execution
            let queued = QueuedCommand(
                id: UUID().uuidString,
                gatewayId: gatewayId,
                gatewayName: userInfo["gatewayName"] as? String ?? "Gateway",
                command: command,
                params: userInfo["params"] as? [String: String] ?? [:],
                queuedAt: Date(),
                expiresAt: Date().addingTimeInterval(300), // 5 min TTL
                urgency: "background"
            )
            pendingCommands.append(queued)
            // Signal drain
            Task {
                await drainQueue()
                completion(.newData)
            }
            
        case .interactive:
            // Send a user-visible notification asking them to open the app
            sendInteractiveNotification(
                command: command,
                gatewayName: userInfo["gatewayName"] as? String ?? "Agent"
            )
            // Queue it for when they tap
            let queued = QueuedCommand(
                id: UUID().uuidString,
                gatewayId: gatewayId,
                gatewayName: userInfo["gatewayName"] as? String ?? "Gateway",
                command: command,
                params: userInfo["params"] as? [String: String] ?? [:],
                queuedAt: Date(),
                expiresAt: Date().addingTimeInterval(120), // 2 min TTL for interactive
                urgency: "interactive"
            )
            pendingCommands.append(queued)
            completion(.newData)
            
        case .informational:
            sendInfoNotification(
                message: userInfo["message"] as? String ?? "Agent update",
                gatewayName: userInfo["gatewayName"] as? String ?? "Agent"
            )
            completion(.newData)
        }
    }
    
    /// Called when app foregrounds — drain all pending commands
    func drainQueue() async {
        let now = Date()
        
        // Remove expired
        pendingCommands.removeAll { $0.isExpired }
        
        // Process remaining
        let toProcess = pendingCommands
        pendingCommands.removeAll()
        
        for command in toProcess {
            // TODO: Route to appropriate GatewayConnection for execution
            // gatewayManager.gateway(for: command.gatewayId)?.executeQueued(command)
            completedCount += 1
        }
        
        lastDrainAt = now
    }
    
    // MARK: - Notifications
    
    private func sendInteractiveNotification(command: String, gatewayName: String) {
        let content = UNMutableNotificationContent()
        content.title = "🦅 \(gatewayName) needs access"
        content.body = interactiveMessage(for: command)
        content.sound = .default
        content.categoryIdentifier = "AGENT_REQUEST"
        content.interruptionLevel = .timeSensitive
        
        let request = UNNotificationRequest(
            identifier: UUID().uuidString,
            content: content,
            trigger: nil // immediate
        )
        
        UNUserNotificationCenter.current().add(request) { _ in }
    }
    
    private func sendInfoNotification(message: String, gatewayName: String) {
        let content = UNMutableNotificationContent()
        content.title = "🦅 \(gatewayName)"
        content.body = message
        content.sound = nil
        
        let request = UNNotificationRequest(
            identifier: UUID().uuidString,
            content: content,
            trigger: nil
        )
        
        UNUserNotificationCenter.current().add(request) { _ in }
    }
    
    private func interactiveMessage(for command: String) -> String {
        switch command {
        case let c where c.hasPrefix("camera"):
            return "Your agent needs to use the camera. Tap to allow."
        case let c where c.hasPrefix("screen"):
            return "Your agent wants to capture the screen. Tap to allow."
        case let c where c.hasPrefix("talk"):
            return "Your agent wants to start a voice conversation. Tap to open."
        case let c where c.hasPrefix("canvas"):
            return "Your agent has something to show you. Tap to view."
        default:
            return "Your agent needs your attention. Tap to open."
        }
    }
    
    // MARK: - Notification Categories (call at app launch)
    
    static func registerNotificationCategories() {
        let allowAction = UNNotificationAction(
            identifier: "ALLOW",
            title: "Allow",
            options: [.foreground]
        )
        let denyAction = UNNotificationAction(
            identifier: "DENY",
            title: "Deny",
            options: [.destructive]
        )
        
        let agentCategory = UNNotificationCategory(
            identifier: "AGENT_REQUEST",
            actions: [allowAction, denyAction],
            intentIdentifiers: [],
            options: [.customDismissAction]
        )
        
        UNUserNotificationCenter.current().setNotificationCategories([agentCategory])
    }
}
