import Foundation
import CryptoKit

// MARK: - Gateway RPC Client

/// Manages a single WebSocket connection to an OpenClaw gateway.
/// Provides typed RPC methods for sessions, chat, cron, snapshot, etc.
class GatewayConnection: ObservableObject, Identifiable {
    let id: UUID
    let name: String
    let url: String
    let token: String
    
    @Published var status: ConnectionStatus = .disconnected
    @Published var sessions: [GatewaySession] = []
    @Published var cronJobs: [GatewayCronJob] = []
    @Published var presence: [PresenceEntry] = []
    @Published var uptimeMs: Int = 0
    @Published var lastRefresh: Date?
    @Published var activityEvents: [ActivityEvent] = []
    
    private var webSocket: URLSessionWebSocketTask?
    private var urlSession: URLSession?
    private var pendingRequests: [String: CheckedContinuation<[String: Any], Error>] = [:]
    private var pingTimer: Timer?
    private var reconnectAttempts = 0
    private let maxReconnectAttempts = 15
    private var reconnectTimer: Timer?
    private var refreshTimer: Timer?
    private let deviceIdentity: DeviceIdentity
    
    enum ConnectionStatus: String {
        case disconnected = "Disconnected"
        case connecting = "Connecting..."
        case connected = "Connected"
        case paired = "Paired ✅"
        case error = "Error"
    }
    
    init(id: UUID = UUID(), name: String, url: String, token: String, deviceIdentity: DeviceIdentity) {
        self.id = id
        self.name = name
        self.url = url
        self.token = token
        self.deviceIdentity = deviceIdentity
    }
    
    // MARK: - Connection
    
    func connect() {
        guard !url.isEmpty else { return }
        
        var urlString = url.trimmingCharacters(in: .whitespacesAndNewlines)
        if urlString.hasSuffix("/") { urlString = String(urlString.dropLast()) }
        guard let wsURL = URL(string: urlString) else {
            DispatchQueue.main.async { self.status = .error }
            return
        }
        
        DispatchQueue.main.async { self.status = .connecting }
        
        let config = URLSessionConfiguration.default
        urlSession = URLSession(configuration: config)
        webSocket = urlSession?.webSocketTask(with: wsURL)
        webSocket?.resume()
        
        listenForMessages()
        startPingTimer()
    }
    
    func disconnect() {
        pingTimer?.invalidate()
        refreshTimer?.invalidate()
        reconnectTimer?.invalidate()
        webSocket?.cancel(with: .goingAway, reason: nil)
        webSocket = nil
        DispatchQueue.main.async { self.status = .disconnected }
    }
    
    // MARK: - RPC Methods
    
    /// List sessions on this gateway
    func listSessions(activeMinutes: Int? = nil, limit: Int? = 50) async throws -> [GatewaySession] {
        var params: [String: Any] = [
            "includeDerivedTitles": true,
            "includeLastMessage": true
        ]
        if let am = activeMinutes { params["activeMinutes"] = am }
        if let l = limit { params["limit"] = l }
        
        let result = try await rpc(method: "sessions.list", params: params)
        guard let items = result["sessions"] as? [[String: Any]] else { return [] }
        
        let parsed = items.compactMap { GatewaySession.from($0, gatewayId: id, gatewayName: name) }
        DispatchQueue.main.async { self.sessions = parsed }
        return parsed
    }
    
    /// Get chat history for a session
    func chatHistory(sessionKey: String, limit: Int? = 50) async throws -> [[String: Any]] {
        var params: [String: Any] = ["sessionKey": sessionKey]
        if let l = limit { params["limit"] = l }
        let result = try await rpc(method: "chat.history", params: params)
        return result["messages"] as? [[String: Any]] ?? []
    }
    
    /// Send a chat message to a session
    func chatSend(sessionKey: String, message: String) async throws -> [String: Any] {
        let params: [String: Any] = [
            "sessionKey": sessionKey,
            "message": message,
            "idempotencyKey": UUID().uuidString,
            "deliver": true
        ]
        return try await rpc(method: "chat.send", params: params)
    }
    
    /// Abort an in-progress chat
    func chatAbort(sessionKey: String) async throws {
        let _ = try await rpc(method: "chat.abort", params: ["sessionKey": sessionKey])
    }
    
    /// Get session usage/cost
    func sessionUsage(sessionKey: String? = nil) async throws -> [String: Any] {
        var params: [String: Any] = [:]
        if let sk = sessionKey { params["key"] = sk }
        return try await rpc(method: "sessions.usage", params: params)
    }
    
    /// List cron jobs
    func listCron(includeDisabled: Bool = true) async throws -> [GatewayCronJob] {
        let result = try await rpc(method: "cron.list", params: ["includeDisabled": includeDisabled])
        guard let items = result["jobs"] as? [[String: Any]] else { return [] }
        let parsed = items.compactMap { GatewayCronJob.from($0, gatewayId: id, gatewayName: name) }
        DispatchQueue.main.async { self.cronJobs = parsed }
        return parsed
    }
    
    /// Run a cron job immediately
    func runCron(jobId: String) async throws {
        let _ = try await rpc(method: "cron.run", params: ["jobId": jobId, "mode": "force"])
    }
    
    /// Get gateway snapshot (health, presence, uptime)
    func getSnapshot() async throws -> [String: Any] {
        let result = try await rpc(method: "snapshot", params: [:])
        
        if let presenceArray = result["presence"] as? [[String: Any]] {
            let parsed = presenceArray.compactMap { PresenceEntry.from($0) }
            DispatchQueue.main.async { self.presence = parsed }
        }
        if let uptime = result["uptimeMs"] as? Int {
            DispatchQueue.main.async { self.uptimeMs = uptime }
        }
        
        return result
    }
    
    /// Inject a system event into a session
    func chatInject(sessionKey: String, message: String, label: String? = nil) async throws {
        var params: [String: Any] = ["sessionKey": sessionKey, "message": message]
        if let l = label { params["label"] = l }
        let _ = try await rpc(method: "chat.inject", params: params)
    }
    
    // MARK: - Periodic Refresh
    
    func startPeriodicRefresh(intervalSeconds: TimeInterval = 15) {
        refreshTimer?.invalidate()
        refreshTimer = Timer.scheduledTimer(withTimeInterval: intervalSeconds, repeats: true) { [weak self] _ in
            Task { [weak self] in
                try? await self?.refreshAll()
            }
        }
        // Initial refresh
        Task { try? await refreshAll() }
    }
    
    func refreshAll() async throws {
        async let _ = try listSessions()
        async let _ = try getSnapshot()
        DispatchQueue.main.async { self.lastRefresh = Date() }
    }
    
    // MARK: - RPC Core
    
    private func rpc(method: String, params: [String: Any]) async throws -> [String: Any] {
        let reqId = UUID().uuidString
        let request: [String: Any] = [
            "type": "req",
            "id": reqId,
            "method": method,
            "params": params
        ]
        
        return try await withCheckedThrowingContinuation { continuation in
            pendingRequests[reqId] = continuation
            sendJSON(request)
            
            // Timeout after 30s
            DispatchQueue.main.asyncAfter(deadline: .now() + 30) { [weak self] in
                if let cont = self?.pendingRequests.removeValue(forKey: reqId) {
                    cont.resume(throwing: GatewayError.timeout)
                }
            }
        }
    }
    
    // MARK: - WebSocket Message Handling
    
    private func listenForMessages() {
        webSocket?.receive { [weak self] result in
            guard let self else { return }
            switch result {
            case .success(let message):
                switch message {
                case .string(let text): self.handleMessage(text)
                case .data(let data):
                    if let text = String(data: data, encoding: .utf8) { self.handleMessage(text) }
                @unknown default: break
                }
                self.listenForMessages()
            case .failure(let error):
                DispatchQueue.main.async {
                    self.status = .error
                    self.scheduleReconnect()
                }
                // Fail all pending requests
                for (_, cont) in self.pendingRequests {
                    cont.resume(throwing: error)
                }
                self.pendingRequests.removeAll()
            }
        }
    }
    
    private func handleMessage(_ text: String) {
        guard let data = text.data(using: .utf8),
              let json = try? JSONSerialization.jsonObject(with: data) as? [String: Any] else { return }
        
        let type = json["type"] as? String ?? ""
        let event = json["event"] as? String ?? ""
        
        switch type {
        case "event":
            handleEvent(event: event, json: json)
            
        case "res":
            let reqId = json["id"] as? String ?? ""
            let ok = json["ok"] as? Bool ?? false
            
            if let continuation = pendingRequests.removeValue(forKey: reqId) {
                if ok {
                    let payload = json["payload"] as? [String: Any] ?? [:]
                    continuation.resume(returning: payload)
                } else {
                    let error = json["error"] as? [String: Any]
                    let message = error?["message"] as? String ?? "Unknown error"
                    continuation.resume(throwing: GatewayError.rpcError(message))
                }
            } else {
                // Might be the connect response
                if ok, let payload = json["payload"] as? [String: Any],
                   let payloadType = payload["type"] as? String,
                   payloadType == "hello-ok" {
                    DispatchQueue.main.async {
                        self.status = .paired
                        self.reconnectAttempts = 0
                        self.reconnectTimer?.invalidate()
                    }
                    startPeriodicRefresh()
                }
            }
            
        case "req":
            // Gateway invoking command on us (node capability)
            // Forward to NodeConnectionManager if needed
            break
            
        default:
            break
        }
    }
    
    private func handleEvent(event: String, json: [String: Any]) {
        switch event {
        case "connect.challenge":
            if let payload = json["payload"] as? [String: Any],
               let nonce = payload["nonce"] as? String {
                sendConnectRequest(nonce: nonce)
            }
            
        case "chat":
            if let payload = json["payload"] as? [String: Any] {
                let actEvent = ActivityEvent(
                    timestamp: Date(),
                    gatewayId: id,
                    gatewayName: name,
                    type: .chat,
                    sessionKey: payload["sessionKey"] as? String ?? "",
                    state: payload["state"] as? String ?? "",
                    summary: extractTextPreview(from: payload),
                    rawPayload: payload
                )
                DispatchQueue.main.async {
                    self.activityEvents.insert(actEvent, at: 0)
                    if self.activityEvents.count > 500 { self.activityEvents.removeLast() }
                }
            }
            
        case "agent":
            if let payload = json["payload"] as? [String: Any] {
                let actEvent = ActivityEvent(
                    timestamp: Date(),
                    gatewayId: id,
                    gatewayName: name,
                    type: .agent,
                    sessionKey: "",
                    state: payload["stream"] as? String ?? "",
                    summary: "",
                    rawPayload: payload
                )
                DispatchQueue.main.async {
                    self.activityEvents.insert(actEvent, at: 0)
                    if self.activityEvents.count > 500 { self.activityEvents.removeLast() }
                }
            }
            
        default:
            break
        }
    }
    
    private func extractTextPreview(from payload: [String: Any]) -> String {
        guard let message = payload["message"] as? [String: Any] else { return "" }
        if let content = message["content"] as? String { return String(content.prefix(100)) }
        if let content = message["content"] as? [[String: Any]] {
            for part in content {
                if let t = part["text"] as? String { return String(t.prefix(100)) }
            }
        }
        return ""
    }
    
    // MARK: - Connect Handshake
    
    private func sendConnectRequest(nonce: String) {
        let ts = Int(Date().timeIntervalSince1970 * 1000)
        let payload = [
            "v2", deviceIdentity.deviceId, "openclaw-ios", "ui", "operator", "",
            String(ts), token, nonce
        ].joined(separator: "|")
        
        let signature = deviceIdentity.sign(payload)
        
        let connectReq: [String: Any] = [
            "type": "req",
            "id": UUID().uuidString,
            "method": "connect",
            "params": [
                "minProtocol": 3,
                "maxProtocol": 3,
                "client": [
                    "id": "openclaw-ios",
                    "version": "1.0.0",
                    "platform": "ios",
                    "mode": "ui"
                ],
                "role": "operator",
                "scopes": ["sessions", "chat", "cron", "snapshot", "nodes"],
                "auth": ["token": token],
                "locale": Locale.current.identifier,
                "userAgent": "talon-ios/1.0.0",
                "device": [
                    "id": deviceIdentity.deviceId,
                    "publicKey": deviceIdentity.publicKeyBase64Url,
                    "signature": signature,
                    "signedAt": ts,
                    "nonce": nonce
                ] as [String: Any]
            ] as [String: Any]
        ]
        sendJSON(connectReq)
    }
    
    // MARK: - Helpers
    
    private func sendJSON(_ dict: [String: Any]) {
        guard let data = try? JSONSerialization.data(withJSONObject: dict),
              let str = String(data: data, encoding: .utf8) else { return }
        webSocket?.send(.string(str)) { _ in }
    }
    
    private func startPingTimer() {
        pingTimer?.invalidate()
        pingTimer = Timer.scheduledTimer(withTimeInterval: 30, repeats: true) { [weak self] _ in
            self?.webSocket?.sendPing { _ in }
        }
    }
    
    private func scheduleReconnect() {
        guard reconnectAttempts < maxReconnectAttempts else { return }
        reconnectAttempts += 1
        let delay = min(Double(reconnectAttempts) * 2.0, 30.0)
        reconnectTimer?.invalidate()
        reconnectTimer = Timer.scheduledTimer(withTimeInterval: delay, repeats: false) { [weak self] _ in
            self?.connect()
        }
    }
}

// MARK: - Error

enum GatewayError: Error, LocalizedError {
    case timeout
    case rpcError(String)
    
    var errorDescription: String? {
        switch self {
        case .timeout: return "Request timed out"
        case .rpcError(let msg): return msg
        }
    }
}
