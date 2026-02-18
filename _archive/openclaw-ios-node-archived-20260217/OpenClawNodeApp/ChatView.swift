import SwiftUI

struct ChatView: View {
    @EnvironmentObject var manager: NodeConnectionManager
    @EnvironmentObject var gatewayManager: GatewayManager
    @State private var messageText = ""
    @State private var selectedGatewayId: UUID?
    @FocusState private var isInputFocused: Bool
    
    /// The gateway connection to use for chat (first paired, or selected)
    private var activeGateway: GatewayConnection? {
        if let id = selectedGatewayId {
            return gatewayManager.gateways.first { $0.id == id && $0.status == .paired }
        }
        return gatewayManager.gateways.first { $0.status == .paired }
    }
    
    private var isConnected: Bool {
        activeGateway?.status == .paired || manager.status == .paired
    }
    
    var body: some View {
        VStack(spacing: 0) {
            // Connection status banner
            if !isConnected {
                HStack {
                    Image(systemName: "wifi.slash")
                    Text("Not connected to any gateway")
                    Spacer()
                    Button("Settings") {
                        // Navigate to settings — user can use tab bar
                    }
                    .font(.caption)
                    .buttonStyle(.bordered)
                }
                .font(.caption)
                .padding(.horizontal)
                .padding(.vertical, 6)
                .background(Color.orange.opacity(0.15))
            } else if let gw = activeGateway {
                HStack(spacing: 6) {
                    Circle().fill(.green).frame(width: 8, height: 8)
                    Text(gw.name)
                        .font(.caption.bold())
                    Spacer()
                    // Gateway picker if multiple
                    if gatewayManager.gateways.filter({ $0.status == .paired }).count > 1 {
                        Menu {
                            ForEach(gatewayManager.gateways.filter { $0.status == .paired }) { g in
                                Button(g.name) { selectedGatewayId = g.id }
                            }
                        } label: {
                            HStack(spacing: 2) {
                                Text("Switch")
                                Image(systemName: "chevron.down")
                            }
                            .font(.caption)
                        }
                    }
                }
                .padding(.horizontal)
                .padding(.vertical, 6)
                .background(Color.green.opacity(0.08))
            }
            
            // Messages
            ScrollViewReader { proxy in
                ScrollView {
                    LazyVStack(alignment: .leading, spacing: 12) {
                        if manager.chatMessages.isEmpty {
                            VStack(spacing: 8) {
                                Text("🦞")
                                    .font(.system(size: 48))
                                Text("Send a message to your agent")
                                    .font(.subheadline)
                                    .foregroundColor(.secondary)
                                if isConnected {
                                    Text("Connected to \(activeGateway?.name ?? "gateway")")
                                        .font(.caption)
                                        .foregroundColor(.green)
                                }
                            }
                            .frame(maxWidth: .infinity)
                            .padding(.top, 80)
                        }
                        
                        ForEach(manager.chatMessages) { msg in
                            ChatBubble(message: msg)
                                .id(msg.id)
                        }
                    }
                    .padding()
                }
                .scrollDismissesKeyboard(.interactively)
                .onTapGesture {
                    isInputFocused = false
                }
                .onChange(of: manager.chatMessages.count) { _, _ in
                    if let last = manager.chatMessages.last {
                        withAnimation(.easeOut(duration: 0.2)) {
                            proxy.scrollTo(last.id, anchor: .bottom)
                        }
                    }
                }
                .onAppear {
                    if let last = manager.chatMessages.last {
                        proxy.scrollTo(last.id, anchor: .bottom)
                    }
                }
            }
            
            Divider()
            
            // Input bar
            HStack(spacing: 8) {
                // Dismiss keyboard button
                if isInputFocused {
                    Button {
                        isInputFocused = false
                    } label: {
                        Image(systemName: "keyboard.chevron.compact.down")
                            .font(.body)
                            .foregroundColor(.secondary)
                    }
                }
                
                TextField("Message your agent...", text: $messageText, axis: .vertical)
                    .textFieldStyle(.plain)
                    .lineLimit(1...5)
                    .focused($isInputFocused)
                    .submitLabel(.send)
                    .onSubmit { sendMessage() }
                
                Button(action: sendMessage) {
                    Image(systemName: "arrow.up.circle.fill")
                        .font(.title2)
                        .foregroundColor(messageText.isEmpty || !isConnected ? .gray : .blue)
                }
                .disabled(messageText.isEmpty || !isConnected)
            }
            .padding(.horizontal, 12)
            .padding(.vertical, 8)
            .background(.ultraThinMaterial)
        }
        .navigationTitle("🦞 Chat")
        .navigationBarTitleDisplayMode(.inline)
        .toolbar {
            ToolbarItemGroup(placement: .keyboard) {
                Spacer()
                Button("Done") {
                    isInputFocused = false
                }
            }
        }
    }
    
    private func sendMessage() {
        let text = messageText.trimmingCharacters(in: .whitespacesAndNewlines)
        guard !text.isEmpty else { return }
        
        // Try sending via the operator gateway connection first (has chat.send RPC)
        if let gw = activeGateway {
            let msg = ChatMessage(text: text, isFromUser: true)
            manager.chatMessages.append(msg)
            messageText = ""
            
            Task {
                do {
                    let _ = try await gw.chatSend(sessionKey: "agent:main", message: text)
                    DebugLog.log("[CHAT] Sent via gateway operator: \(text.prefix(40))")
                } catch {
                    DebugLog.log("[CHAT] Gateway send failed: \(error.localizedDescription), falling back to node")
                    // Fall back to node connection
                    manager.sendChatMessage(text)
                }
            }
        } else {
            // Fall back to node connection
            manager.sendChatMessage(text)
            messageText = ""
        }
    }
}

struct ChatBubble: View {
    let message: ChatMessage
    
    var body: some View {
        HStack {
            if message.isFromUser { Spacer(minLength: 60) }
            
            VStack(alignment: message.isFromUser ? .trailing : .leading, spacing: 4) {
                if !message.isFromUser {
                    Text(message.agentName ?? "Agent")
                        .font(.caption2.weight(.semibold))
                        .foregroundColor(.secondary)
                }
                
                Text(message.text)
                    .padding(.horizontal, 12)
                    .padding(.vertical, 8)
                    .background(
                        message.isFromUser
                            ? Color.blue
                            : Color(.systemGray5)
                    )
                    .foregroundColor(message.isFromUser ? .white : .primary)
                    .clipShape(RoundedRectangle(cornerRadius: 16))
                    .textSelection(.enabled)
                
                Text(message.timestamp, style: .time)
                    .font(.caption2)
                    .foregroundColor(.secondary)
            }
            
            if !message.isFromUser { Spacer(minLength: 60) }
        }
    }
}

struct ChatMessage: Identifiable {
    let id = UUID()
    let text: String
    let isFromUser: Bool
    let agentName: String?
    let timestamp: Date
    
    init(text: String, isFromUser: Bool, agentName: String? = nil) {
        self.text = text
        self.isFromUser = isFromUser
        self.agentName = agentName
        self.timestamp = Date()
    }
}

#Preview {
    NavigationStack {
        ChatView()
            .environmentObject(NodeConnectionManager())
            .environmentObject(GatewayManager())
    }
}
