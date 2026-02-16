import ActivityKit
import SwiftUI
import WidgetKit

// MARK: - Live Activity for Agent Status on Lock Screen + Dynamic Island

struct AgentActivityAttributes: ActivityAttributes {
    public struct ContentState: Codable, Hashable {
        var gatewayCount: Int
        var activeSessionCount: Int
        var lastEvent: String
        var lastEventTime: Date
        var statusEmoji: String
    }
    
    var agentName: String
}

// MARK: - Live Activity Manager

@MainActor
@Observable
final class AgentLiveActivityManager {
    private var currentActivity: Activity<AgentActivityAttributes>?
    
    var isRunning: Bool {
        currentActivity != nil
    }
    
    func startMonitoring(gatewayCount: Int, sessionCount: Int) {
        guard ActivityAuthorizationInfo().areActivitiesEnabled else { return }
        
        let attributes = AgentActivityAttributes(agentName: "Talon")
        let state = AgentActivityAttributes.ContentState(
            gatewayCount: gatewayCount,
            activeSessionCount: sessionCount,
            lastEvent: "Monitoring...",
            lastEventTime: Date(),
            statusEmoji: "🦅"
        )
        
        let content = ActivityContent(state: state, staleDate: Date().addingTimeInterval(300))
        
        do {
            currentActivity = try Activity.request(
                attributes: attributes,
                content: content,
                pushType: .token // Enable push updates from server
            )
        } catch {
            // Live Activities not available
        }
    }
    
    func update(gatewayCount: Int, sessionCount: Int, lastEvent: String) {
        guard let activity = currentActivity else { return }
        
        let state = AgentActivityAttributes.ContentState(
            gatewayCount: gatewayCount,
            activeSessionCount: sessionCount,
            lastEvent: String(lastEvent.prefix(50)),
            lastEventTime: Date(),
            statusEmoji: sessionCount > 0 ? "🟢" : "⏸️"
        )
        
        let content = ActivityContent(state: state, staleDate: Date().addingTimeInterval(300))
        
        Task {
            await activity.update(content)
        }
    }
    
    func stop() {
        guard let activity = currentActivity else { return }
        let finalState = AgentActivityAttributes.ContentState(
            gatewayCount: 0,
            activeSessionCount: 0,
            lastEvent: "Disconnected",
            lastEventTime: Date(),
            statusEmoji: "⏹️"
        )
        let content = ActivityContent(state: finalState, staleDate: nil)
        Task {
            await activity.end(content, dismissalPolicy: .immediate)
            self.currentActivity = nil
        }
    }
}
