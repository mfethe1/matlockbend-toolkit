import SwiftUI

/// Talon's root tab view — merges OpenClaw node features with multi-gateway command center.
///
/// Tabs:
/// 1. Dashboard — fleet overview, gateway grid, active sessions, live activity
/// 2. Screen/Canvas — OpenClaw's canvas + screen (from upstream)
/// 3. Sessions — multi-gateway session browser with deep dive
/// 4. Voice — voice wake + talk mode (from upstream)
/// 5. Settings — gateway management, node config, notification preferences
struct TalonRootTabs: View {
    @Environment(NodeAppModel.self) private var appModel
    @Environment(VoiceWakeManager.self) private var voiceWake
    @EnvironmentObject var gatewayManager: GatewayManager
    @AppStorage(VoiceWakePreferences.enabledKey) private var voiceWakeEnabled: Bool = false
    @State private var selectedTab: Int = 0
    @State private var voiceWakeToastText: String?
    @State private var toastDismissTask: Task<Void, Never>?

    var body: some View {
        TabView(selection: $selectedTab) {
            // Tab 1: Multi-Gateway Dashboard (NEW — Talon exclusive)
            NavigationStack {
                DashboardView()
            }
            .tabItem { Label("Dashboard", systemImage: "square.grid.2x2.fill") }
            .tag(0)
            
            // Tab 2: Canvas/Screen (from OpenClaw upstream)
            ScreenTab()
                .tabItem { Label("Screen", systemImage: "rectangle.and.hand.point.up.left") }
                .tag(1)

            // Tab 3: Session Browser (NEW — Talon exclusive)
            NavigationStack {
                SessionsView()
            }
            .tabItem { Label("Sessions", systemImage: "bubble.left.and.bubble.right.fill") }
            .tag(2)

            // Tab 4: Voice (from OpenClaw upstream)
            VoiceTab()
                .tabItem { Label("Voice", systemImage: "mic") }
                .tag(3)

            // Tab 5: Settings (merged upstream + our gateway management)
            SettingsTab()
                .tabItem { Label("Settings", systemImage: "gearshape") }
                .tag(4)
        }
        .overlay(alignment: .topLeading) {
            StatusPill(
                gateway: gatewayStatus,
                voiceWakeEnabled: voiceWakeEnabled,
                activity: statusActivity,
                onTap: { selectedTab = 4 })
                .padding(.leading, 10)
                .safeAreaPadding(.top, 10)
        }
        .overlay(alignment: .topLeading) {
            if let voiceWakeToastText, !voiceWakeToastText.isEmpty {
                VoiceWakeToast(command: voiceWakeToastText)
                    .padding(.leading, 10)
                    .safeAreaPadding(.top, 58)
                    .transition(.move(edge: .top).combined(with: .opacity))
            }
        }
        .onChange(of: voiceWake.lastTriggeredCommand) { _, newValue in
            guard let newValue else { return }
            let trimmed = newValue.trimmingCharacters(in: .whitespacesAndNewlines)
            guard !trimmed.isEmpty else { return }
            toastDismissTask?.cancel()
            withAnimation(.spring(response: 0.25, dampingFraction: 0.85)) {
                voiceWakeToastText = trimmed
            }
            toastDismissTask = Task {
                try? await Task.sleep(nanoseconds: 2_300_000_000)
                await MainActor.run {
                    withAnimation(.easeOut(duration: 0.25)) { voiceWakeToastText = nil }
                }
            }
        }
    }
    
    private var gatewayStatus: StatusPill.GatewayState {
        // Check both the primary node connection AND multi-gateway connections
        if appModel.gatewayServerName != nil { return .connected }
        if gatewayManager.connectedCount > 0 { return .connected }
        
        let text = appModel.gatewayStatusText
        if text.localizedCaseInsensitiveContains("connecting") { return .connecting }
        if text.localizedCaseInsensitiveContains("error") { return .error }
        return .disconnected
    }
    
    private var statusActivity: StatusPill.Activity? {
        StatusActivityBuilder.build(
            appModel: appModel,
            voiceWakeEnabled: voiceWakeEnabled,
            cameraHUDText: appModel.cameraHUDText,
            cameraHUDKind: appModel.cameraHUDKind)
    }
}
