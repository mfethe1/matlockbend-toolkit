import AppIntents
import Foundation

// MARK: - Siri / App Intents Integration
// "Hey Siri, ask Talon to check my blood sugar"
// "Hey Siri, ask my agent to get my location"
// "Hey Siri, what are my agents doing?"

struct AskAgentIntent: AppIntent {
    static var title: LocalizedStringResource = "Ask Agent"
    static var description = IntentDescription("Send a message to your AI agent via Talon")
    static var openAppWhenRun: Bool = false
    
    @Parameter(title: "Message")
    var message: String
    
    @Parameter(title: "Gateway", default: "default")
    var gateway: String
    
    func perform() async throws -> some IntentResult & ReturnsValue<String> & ProvidesDialog {
        // TODO: Connect to GatewayManager, send chat.send, wait for response
        // For now, return a placeholder
        let response = "Message sent to agent: \(message)"
        return .result(value: response, dialog: IntentDialog(stringLiteral: response))
    }
}

struct AgentStatusIntent: AppIntent {
    static var title: LocalizedStringResource = "Agent Status"
    static var description = IntentDescription("Check what your AI agents are doing")
    static var openAppWhenRun: Bool = false
    
    func perform() async throws -> some IntentResult & ReturnsValue<String> & ProvidesDialog {
        // TODO: Query GatewayManager for fleet status
        let response = "Checking agent status..."
        return .result(value: response, dialog: IntentDialog(stringLiteral: response))
    }
}

struct CheckGlucoseIntent: AppIntent {
    static var title: LocalizedStringResource = "Check Blood Sugar"
    static var description = IntentDescription("Get your latest blood glucose reading via Talon")
    static var openAppWhenRun: Bool = false
    
    func perform() async throws -> some IntentResult & ReturnsValue<String> & ProvidesDialog {
        // TODO: Read from HealthKit directly or route through agent
        let response = "Checking blood glucose..."
        return .result(value: response, dialog: IntentDialog(stringLiteral: response))
    }
}

// MARK: - Shortcuts Provider

struct TalonShortcuts: AppShortcutsProvider {
    static var appShortcuts: [AppShortcut] {
        AppShortcut(
            intent: AskAgentIntent(),
            phrases: [
                "Ask \(.applicationName) \(\.$message)",
                "Tell \(.applicationName) \(\.$message)",
                "Ask my agent \(\.$message)"
            ],
            shortTitle: "Ask Agent",
            systemImageName: "bubble.left.fill"
        )
        
        AppShortcut(
            intent: AgentStatusIntent(),
            phrases: [
                "What are my agents doing in \(.applicationName)",
                "Agent status in \(.applicationName)",
                "\(.applicationName) status"
            ],
            shortTitle: "Agent Status",
            systemImageName: "chart.bar.fill"
        )
        
        AppShortcut(
            intent: CheckGlucoseIntent(),
            phrases: [
                "Check my blood sugar with \(.applicationName)",
                "What's my glucose in \(.applicationName)"
            ],
            shortTitle: "Check Blood Sugar",
            systemImageName: "heart.fill"
        )
    }
}
