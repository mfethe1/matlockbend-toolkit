import SwiftUI

struct ChatView: View {
    @EnvironmentObject var manager: NodeConnectionManager
    @EnvironmentObject var gatewayManager: GatewayManager
    @State private var messageText = ""
    @FocusState private var isInputFocused: Bool
    
    var body: some View {
        VStack(spacing: 0) {
            // Connection status banner
            if manager.status != .paired {
                HStack {
                    Image(systemName: "wifi.slash")
                    Text(manager.status.rawValue)
                    Spacer()
                    if manager.status == .error {
                        Button("Retry") { manager.connect() }
                            .font(.caption)
                            .buttonStyle(.bordered)
                    }
                }
                .font(.caption)
                .padding(.horizontal)
                .padding(.vertical, 6)
                .background(Color.orange.opacity(0.15))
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
                .onChange(of: manager.chatMessages.count) { _, _ in
                    if let last = manager.chatMessages.last {
                        withAnimation(.easeOut(duration: 0.2)) {
                            proxy.scrollTo(last.id, anchor: .bottom)
                        }
                    }
                }
                .onAppear {
                    // Scroll to bottom on appear
                    if let last = manager.chatMessages.last {
                        proxy.scrollTo(last.id, anchor: .bottom)
                    }
                }
            }
            
            Divider()
            
            // Input bar
            HStack(spacing: 12) {
                TextField("Message your agent...", text: $messageText, axis: .vertical)
                    .textFieldStyle(.plain)
                    .lineLimit(1...5)
                    .focused($isInputFocused)
                    .onSubmit { sendMessage() }
                
                Button(action: sendMessage) {
                    Image(systemName: "arrow.up.circle.fill")
                        .font(.title2)
                        .foregroundColor(messageText.isEmpty ? .gray : .blue)
                }
                .disabled(messageText.isEmpty || manager.status != .paired)
            }
            .padding(.horizontal)
            .padding(.vertical, 10)
            .background(.ultraThinMaterial)
        }
        .navigationTitle("🦞 Chat")
        .navigationBarTitleDisplayMode(.inline)
    }
    
    private func sendMessage() {
        let text = messageText.trimmingCharacters(in: .whitespacesAndNewlines)
        guard !text.isEmpty else { return }
        
        manager.sendChatMessage(text)
        messageText = ""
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
    }
}
