import AppIntents
import Foundation

// MARK: - Siri / App Intents Integration

struct AskAgentIntent: AppIntent {
    static let title: LocalizedStringResource = "Ask Agent"
    static let description: IntentDescription = "Send a message to your AI agent via Talon"
    static let openAppWhenRun: Bool = true
    
    @Parameter(title: "Message")
    var message: String
    
    func perform() async throws -> some IntentResult & ReturnsValue<String> & ProvidesDialog {
        let response = "Message sent to agent: \(message)"
        return .result(value: response, dialog: IntentDialog(stringLiteral: response))
    }
}

struct AgentStatusIntent: AppIntent {
    static let title: LocalizedStringResource = "Agent Status"
    static let description: IntentDescription = "Check what your AI agents are doing"
    static let openAppWhenRun: Bool = true
    
    func perform() async throws -> some IntentResult & ReturnsValue<String> & ProvidesDialog {
        let response = "Checking agent status..."
        return .result(value: response, dialog: IntentDialog(stringLiteral: response))
    }
}

struct TalonShortcuts: AppShortcutsProvider {
    static var appShortcuts: [AppShortcut] {
        AppShortcut(
            intent: AgentStatusIntent(),
            phrases: [
                "What are my agents doing in \(.applicationName)",
                "Check \(.applicationName) status"
            ],
            shortTitle: "Agent Status",
            systemImageName: "chart.bar.fill"
        )
    }
}
