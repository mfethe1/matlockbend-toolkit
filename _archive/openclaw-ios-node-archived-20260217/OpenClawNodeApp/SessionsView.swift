import SwiftUI

// MARK: - Sessions Browser

struct SessionsView: View {
    @EnvironmentObject var gatewayManager: GatewayManager
    @State private var filter: SessionFilter = .all
    @State private var searchText = ""
    @State private var selectedSession: GatewaySession?
    
    enum SessionFilter: String, CaseIterable {
        case all = "All"
        case active = "Active"
    }
    
    var filteredSessions: [GatewaySession] {
        var sessions = gatewayManager.allSessions
        
        switch filter {
        case .active: sessions = sessions.filter { $0.isActive }
        case .all: break
        }
        
        if !searchText.isEmpty {
            sessions = sessions.filter {
                $0.displayTitle.localizedCaseInsensitiveContains(searchText) ||
                $0.sessionKey.localizedCaseInsensitiveContains(searchText) ||
                ($0.lastMessage?.localizedCaseInsensitiveContains(searchText) ?? false)
            }
        }
        
        return sessions
    }
    
    var body: some View {
        VStack(spacing: 0) {
            // Filter
            Picker("Filter", selection: $filter) {
                ForEach(SessionFilter.allCases, id: \.self) { f in
                    Text(f.rawValue).tag(f)
                }
            }
            .pickerStyle(.segmented)
            .padding()
            
            // List
            List(filteredSessions) { session in
                SessionRow(session: session)
                    .contentShape(Rectangle())
                    .onTapGesture {
                        selectedSession = session
                    }
            }
            .listStyle(.plain)
            .searchable(text: $searchText, prompt: "Search sessions...")
        }
        .navigationTitle("Sessions (\(filteredSessions.count))")
        .sheet(item: $selectedSession) { session in
            NavigationStack {
                SessionDetailView(session: session)
            }
        }
        .refreshable {
            gatewayManager.refreshAll()
        }
    }
}

// MARK: - Session Detail (Chat History + Send)

struct SessionDetailView: View {
    let session: GatewaySession
    @EnvironmentObject var gatewayManager: GatewayManager
    @State private var messages: [[String: Any]] = []
    @State private var messageText = ""
    @State private var isLoading = true
    @State private var error: String?
    @Environment(\.dismiss) private var dismiss
    
    var body: some View {
        VStack(spacing: 0) {
            // Session info header
            sessionHeader
            
            Divider()
            
            // Messages
            if isLoading {
                Spacer()
                ProgressView("Loading history...")
                Spacer()
            } else if let error {
                Spacer()
                VStack(spacing: 12) {
                    Text("Error: \(error)")
                        .foregroundColor(.red)
                    Button("Retry") {
                        isLoading = true
                        self.error = nil
                        Task { await loadHistory() }
                    }
                    .buttonStyle(.bordered)
                }
                .padding()
                Spacer()
            } else {
                ScrollViewReader { proxy in
                    ScrollView {
                        LazyVStack(alignment: .leading, spacing: 8) {
                            ForEach(Array(messages.enumerated()), id: \.offset) { idx, msg in
                                MessageBubble(message: msg)
                                    .id(idx)
                            }
                        }
                        .padding()
                    }
                    .onChange(of: messages.count) { _, _ in
                        if !messages.isEmpty {
                            proxy.scrollTo(messages.count - 1, anchor: .bottom)
                        }
                    }
                }
            }
            
            Divider()
            
            // Send bar
            HStack(spacing: 12) {
                TextField("Send to \(session.gatewayName)...", text: $messageText, axis: .vertical)
                    .textFieldStyle(.plain)
                    .lineLimit(1...3)
                
                Button(action: sendMessage) {
                    Image(systemName: "arrow.up.circle.fill")
                        .font(.title2)
                        .foregroundColor(messageText.isEmpty ? .gray : .blue)
                }
                .disabled(messageText.isEmpty)
            }
            .padding(.horizontal)
            .padding(.vertical, 10)
            .background(.ultraThinMaterial)
        }
        .navigationTitle(session.displayTitle)
        .navigationBarTitleDisplayMode(.inline)
        .toolbar {
            ToolbarItem(placement: .topBarTrailing) {
                Menu {
                    Button("Abort Run", systemImage: "stop.circle") { abortSession() }
                    Button("Compact", systemImage: "arrow.down.right.and.arrow.up.left") {}
                    Button("Reset", systemImage: "arrow.counterclockwise", role: .destructive) {}
                } label: {
                    Image(systemName: "ellipsis.circle")
                }
            }
        }
        .task { await loadHistory() }
    }
    
    private var sessionHeader: some View {
        HStack {
            Text(session.agentEmoji)
            VStack(alignment: .leading, spacing: 2) {
                Text(session.sessionKey)
                    .font(.caption.monospaced())
                HStack(spacing: 8) {
                    Text(session.gatewayName)
                        .font(.caption2)
                        .padding(.horizontal, 6)
                        .padding(.vertical, 2)
                        .background(Color(.systemGray5))
                        .cornerRadius(4)
                    if let model = session.model {
                        Text(model)
                            .font(.caption2)
                            .foregroundColor(.secondary)
                    }
                    Text(session.timeAgo)
                        .font(.caption2)
                        .foregroundColor(.secondary)
                }
            }
            Spacer()
        }
        .padding()
    }
    
    private func loadHistory() async {
        guard let gw = gatewayManager.gateway(for: session.gatewayId) else {
            error = "Gateway not found"
            isLoading = false
            return
        }
        do {
            messages = try await gw.chatHistory(sessionKey: session.sessionKey, limit: 100)
            isLoading = false
        } catch {
            self.error = error.localizedDescription
            isLoading = false
        }
    }
    
    private func sendMessage() {
        let text = messageText.trimmingCharacters(in: .whitespacesAndNewlines)
        guard !text.isEmpty, let gw = gatewayManager.gateway(for: session.gatewayId) else { return }
        messageText = ""
        Task {
            do {
                let _ = try await gw.chatSend(sessionKey: session.sessionKey, message: text)
                await loadHistory() // refresh
            } catch {
                self.error = error.localizedDescription
            }
        }
    }
    
    private func abortSession() {
        guard let gw = gatewayManager.gateway(for: session.gatewayId) else { return }
        Task { try? await gw.chatAbort(sessionKey: session.sessionKey) }
    }
}

// MARK: - Message Bubble

struct MessageBubble: View {
    let message: [String: Any]
    
    var body: some View {
        let role = message["role"] as? String ?? "unknown"
        let text = extractText()
        let isUser = role == "user"
        
        HStack {
            if isUser { Spacer(minLength: 40) }
            
            VStack(alignment: isUser ? .trailing : .leading, spacing: 2) {
                Text(role.capitalized)
                    .font(.caption2.bold())
                    .foregroundColor(.secondary)
                
                Text(text)
                    .padding(.horizontal, 12)
                    .padding(.vertical, 8)
                    .background(isUser ? Color.blue : Color(.systemGray5))
                    .foregroundColor(isUser ? .white : .primary)
                    .clipShape(RoundedRectangle(cornerRadius: 14))
            }
            
            if !isUser { Spacer(minLength: 40) }
        }
    }
    
    private func extractText() -> String {
        if let content = message["content"] as? String { return content }
        if let content = message["content"] as? [[String: Any]] {
            return content.compactMap { $0["text"] as? String }.joined(separator: "\n")
        }
        return "[no content]"
    }
}

#Preview {
    NavigationStack {
        SessionsView()
            .environmentObject(GatewayManager())
    }
}
