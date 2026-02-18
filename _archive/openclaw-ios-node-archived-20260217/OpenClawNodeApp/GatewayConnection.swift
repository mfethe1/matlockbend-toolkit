import Foundation
import CryptoKit
import Security
import os.log

private let gwLog = Logger(subsystem: "ai.openclaw.node", category: "Gateway")

/// Debug log that writes to a file for troubleshooting connection issues
enum DebugLog {
    private static let fileURL: URL? = {
        FileManager.default.urls(for: .documentDirectory, in: .userDomainMask).first?
            .appendingPathComponent("openclaw-debug.log")
    }()
    
    static func log(_ message: String) {
        let ts = ISO8601DateFormatter().string(from: Date())
        let line = "[\(ts)] \(message)\n"
        gwLog.info("\(line, privacy: .public)")
        
        guard let url = fileURL else { return }
        if let handle = try? FileHandle(forWritingTo: url) {
            defer { try? handle.close() }
            _ = try? handle.seekToEnd()
            if let data = line.data(using: .utf8) {
                try? handle.write(contentsOf: data)
            }
        } else {
            try? line.data(using: .utf8)?.write(to: url, options: .atomic)
        }
    }
    
    static func read() -> String {
        guard let url = fileURL, let data = try? Data(contentsOf: url) else { return "(no log)" }
        return String(data: data, encoding: .utf8) ?? "(unreadable)"
    }
    
    static func clear() {
        guard let url = fileURL else { return }
        try? FileManager.default.removeItem(at: url)
    }
}

// MARK: - Gateway RPC Client

/// Manages a single WebSocket connection to an OpenClaw gateway.
/// Provides typed RPC methods for sessions, chat, cron, snapshot, etc.
class GatewayConnection: ObservableObject, Identifiable, @unchecked Sendable {
    let id: UUID
    var name: String
    var url: String
    var token: String
    
    @Published var status: ConnectionStatus = .disconnected
    @Published var sessions: [GatewaySession] = []
    @Published var cronJobs: [GatewayCronJob] = []
    @Published var presence: [PresenceEntry] = []
    @Published var uptimeMs: Int = 0
    @Published var lastRefresh: Date?
    @Published var activityEvents: [ActivityEvent] = []
    @Published var lastError: String?
    @Published var tlsFingerprint: String?
    
    /// Callback for chat events — used to bridge to NodeConnectionManager's chat display
    var onChatEvent: ((_ text: String, _ sessionKey: String, _ agentName: String, _ state: String) -> Void)?
    
    private var webSocket: URLSessionWebSocketTask?
    private var urlSession: URLSession?
    private var tlsDelegate: GatewayTLSDelegate?
    private var pendingRequests: [String: CheckedContinuation<[String: Any], Error>] = [:]
    private var pingTimer: Timer?
    private var reconnectAttempts = 0
    private let maxReconnectAttempts = 15
    private var reconnectTimer: Timer?
    private var refreshTimer: Timer?
    private let deviceIdentity: DeviceIdentity
    
    /// Stored TLS fingerprints keyed by gateway stableID (persisted in UserDefaults)
    private static let tlsStoreKey = "ai.openclaw.gateway.tls"
    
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
    
    /// Determines if a host requires TLS (Tailscale MagicDNS, public domains, etc.)
    private static func shouldForceTLS(host: String) -> Bool {
        let trimmed = host.trimmingCharacters(in: .whitespacesAndNewlines).lowercased()
        if trimmed.isEmpty { return false }
        // Tailscale MagicDNS domains always need TLS
        return trimmed.hasSuffix(".ts.net") || trimmed.hasSuffix(".ts.net.")
    }
    
    /// Normalizes user input into a proper WSS URL, handling Tailscale and port defaults
    static func normalizeURL(_ input: String) -> URL? {
        var raw = input.trimmingCharacters(in: .whitespacesAndNewlines)
        if raw.hasSuffix("/") { raw = String(raw.dropLast()) }
        guard !raw.isEmpty else { return nil }
        
        // If user entered just a hostname or hostname:port (no scheme), add wss://
        if !raw.contains("://") {
            let forceTLS = shouldForceTLS(host: raw.components(separatedBy: ":").first ?? raw)
            let scheme = forceTLS ? "wss" : "wss" // Default to wss always for security
            raw = "\(scheme)://\(raw)"
        }
        
        // Upgrade ws:// to wss:// for Tailscale hosts
        if raw.hasPrefix("ws://") {
            let hostPart = raw.replacingOccurrences(of: "ws://", with: "")
                .components(separatedBy: ":").first?
                .components(separatedBy: "/").first ?? ""
            if shouldForceTLS(host: hostPart) {
                raw = raw.replacingOccurrences(of: "ws://", with: "wss://")
            }
        }
        
        // Convert http(s):// to ws(s)://
        if raw.hasPrefix("http://") { raw = raw.replacingOccurrences(of: "http://", with: "ws://") }
        if raw.hasPrefix("https://") { raw = raw.replacingOccurrences(of: "https://", with: "wss://") }
        
        guard var components = URLComponents(string: raw) else { return nil }
        
        // Default port for Tailscale .ts.net hosts is 443, otherwise 18789
        if components.port == nil {
            let host = components.host?.lowercased() ?? ""
            if shouldForceTLS(host: host) {
                components.port = 443
            } else {
                components.port = 18789
            }
        }
        
        return components.url
    }
    
    /// Load stored TLS fingerprint for a gateway
    static func loadTLSFingerprint(stableID: String) -> String? {
        let store = UserDefaults.standard.dictionary(forKey: tlsStoreKey) as? [String: String] ?? [:]
        return store[stableID]
    }
    
    /// Save TLS fingerprint for a gateway (TOFU)
    static func saveTLSFingerprint(_ fingerprint: String, stableID: String) {
        var store = UserDefaults.standard.dictionary(forKey: tlsStoreKey) as? [String: String] ?? [:]
        store[stableID] = fingerprint
        UserDefaults.standard.set(store, forKey: tlsStoreKey)
    }
    
    func connect() {
        guard !url.isEmpty else { return }
        
        // Cancel any existing connection first to prevent leaks
        webSocket?.cancel(with: .goingAway, reason: nil)
        urlSession?.invalidateAndCancel()
        webSocket = nil
        urlSession = nil
        tlsDelegate = nil
        
        guard let wsURL = GatewayConnection.normalizeURL(url) else {
            DispatchQueue.main.async {
                self.status = .error
                self.lastError = "Invalid URL: \(self.url)"
            }
            return
        }
        
        DispatchQueue.main.async {
            self.status = .connecting
            self.lastError = nil
        }
        
        let config = URLSessionConfiguration.default
        config.waitsForConnectivity = true
        
        let useTLS = wsURL.scheme == "wss"
        let stableID = id.uuidString
        let storedFingerprint = GatewayConnection.loadTLSFingerprint(stableID: stableID)
        
        if useTLS {
            // Use custom TLS delegate that handles:
            // 1. Tailscale MagicDNS self-signed certs (TOFU)
            // 2. Standard CA-signed certs
            // 3. Pinned fingerprints for known gateways
            let delegate = GatewayTLSDelegate(
                expectedFingerprint: storedFingerprint,
                allowTOFU: storedFingerprint == nil, // TOFU on first connect
                stableID: stableID
            )
            self.tlsDelegate = delegate
            urlSession = URLSession(configuration: config, delegate: delegate, delegateQueue: nil)
        } else {
            urlSession = URLSession(configuration: config)
        }
        
        DebugLog.log("[GW:\(self.name)] Connecting to \(wsURL.absoluteString) (TLS: \(useTLS), pinned: \(storedFingerprint != nil))")
        
        webSocket = urlSession?.webSocketTask(with: wsURL)
        webSocket?.maximumMessageSize = 16 * 1024 * 1024 // 16MB like upstream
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
        urlSession?.invalidateAndCancel()
        urlSession = nil
        tlsDelegate = nil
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
        DebugLog.log("[GW:\(self.name)] sessions.list result keys: \(result.keys.sorted()), sessions type: \(type(of: result["sessions"] as Any))")
        guard let items = result["sessions"] as? [[String: Any]] else {
            DebugLog.log("[GW:\(self.name)] sessions.list: no 'sessions' array in result! Raw: \(String(describing: result).prefix(500))")
            return []
        }
        
        DebugLog.log("[GW:\(self.name)] sessions.list: \(items.count) sessions parsed")
        let parsed = items.compactMap { GatewaySession.from($0, gatewayId: id, gatewayName: name) }
        DebugLog.log("[GW:\(self.name)] sessions.list: \(parsed.count) valid sessions after parsing")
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
        DebugLog.log("[GW:\(self.name)] refreshAll starting...")
        do {
            let s = try await listSessions()
            DebugLog.log("[GW:\(self.name)] refreshAll done: \(s.count) sessions")
        } catch {
            DebugLog.log("[GW:\(self.name)] refreshAll sessions ERROR: \(error)")
        }
        do {
            let _ = try await listCron()
        } catch {
            DebugLog.log("[GW:\(self.name)] refreshAll cron ERROR: \(error)")
        }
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
        
        DebugLog.log("[GW:\(self.name)] RPC → \(method) id=\(reqId.prefix(8))")
        
        return try await withCheckedThrowingContinuation { continuation in
            pendingRequests[reqId] = continuation
            sendJSON(request)
            
            // Timeout after 30s
            DispatchQueue.main.asyncAfter(deadline: .now() + 30) { [weak self] in
                if let cont = self?.pendingRequests.removeValue(forKey: reqId) {
                    DebugLog.log("[GW:\(self?.name ?? "?")] RPC TIMEOUT: \(method) id=\(reqId.prefix(8))")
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
                DebugLog.log("[GW:\(self.name)] Received message")
                switch message {
                case .string(let text):
                    DebugLog.log("[GW:\(self.name)] Text: \(text.prefix(200))")
                    self.handleMessage(text)
                case .data(let data):
                    DebugLog.log("[GW:\(self.name)] Data: \(data.count) bytes")
                    if let text = String(data: data, encoding: .utf8) { self.handleMessage(text) }
                @unknown default: break
                }
                self.listenForMessages()
            case .failure(let error):
                DebugLog.log("[GW:\(self.name)] WebSocket ERROR: \(error.localizedDescription) (\(error))")
                DispatchQueue.main.async {
                    self.status = .error
                    self.lastError = error.localizedDescription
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
            
            DebugLog.log("[GW:\(self.name)] RPC ← res id=\(reqId.prefix(8)) ok=\(ok)")
            
            if let continuation = pendingRequests.removeValue(forKey: reqId) {
                if ok {
                    let payload = json["payload"] as? [String: Any] ?? [:]
                    DebugLog.log("[GW:\(self.name)] RPC ← payload keys: \(payload.keys.sorted())")
                    continuation.resume(returning: payload)
                } else {
                    let error = json["error"] as? [String: Any]
                    let message = error?["message"] as? String ?? "Unknown error"
                    let code = error?["code"] as? String ?? "?"
                    DebugLog.log("[GW:\(self.name)] RPC ← ERROR: \(code) \(message)")
                    continuation.resume(throwing: GatewayError.rpcError(message))
                }
            } else {
                // Might be the connect response
                DebugLog.log("[GW:\(self.name)] RPC ← no pending request for id=\(reqId.prefix(8)), checking hello-ok...")
                if ok, let payload = json["payload"] as? [String: Any],
                   let payloadType = payload["type"] as? String,
                   payloadType == "hello-ok" {
                    DebugLog.log("[GW:\(self.name)] ✅ hello-ok! Starting periodic refresh...")
                    DispatchQueue.main.async {
                        self.status = .paired
                        self.reconnectAttempts = 0
                        self.reconnectTimer?.invalidate()
                    }
                    startPeriodicRefresh()
                } else {
                    DebugLog.log("[GW:\(self.name)] Unmatched res: \(String(text.prefix(300)))")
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
                let sessionKey = payload["sessionKey"] as? String ?? ""
                let state = payload["state"] as? String ?? ""
                let summary = extractTextPreview(from: payload)
                let gwId = id
                let gwName = name
                
                // Extract chat text before async to avoid Swift 6 data race
                var chatText: String?
                if (state == "final" || state == "complete"),
                   let message = payload["message"] as? [String: Any],
                   let role = message["role"] as? String, role == "assistant" {
                    var text = ""
                    if let content = message["content"] as? [[String: Any]] {
                        for part in content {
                            if let t = part["text"] as? String { text += t }
                        }
                    } else if let content = message["content"] as? String {
                        text = content
                    }
                    if !text.isEmpty { chatText = text }
                }
                
                DispatchQueue.main.async { [weak self] in
                    guard let self else { return }
                    let actEvent = ActivityEvent(
                        timestamp: Date(), gatewayId: gwId, gatewayName: gwName,
                        type: .chat, sessionKey: sessionKey, state: state,
                        summary: summary, rawPayload: [:]
                    )
                    self.activityEvents.insert(actEvent, at: 0)
                    if self.activityEvents.count > 500 { self.activityEvents.removeLast() }
                    
                    // Forward chat responses to the chat view
                    if let chatText {
                        let agentName = sessionKey.contains("main") ? self.name : "Agent"
                        self.onChatEvent?(chatText, sessionKey, agentName, state)
                    }
                }
            }
            
        case "agent":
            if let payload = json["payload"] as? [String: Any] {
                let stream = payload["stream"] as? String ?? ""
                let gwId = id
                let gwName = name
                DispatchQueue.main.async { [weak self] in
                    guard let self else { return }
                    let actEvent = ActivityEvent(
                        timestamp: Date(), gatewayId: gwId, gatewayName: gwName,
                        type: .agent, sessionKey: "", state: stream,
                        summary: "", rawPayload: [:]
                    )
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
        let scopes = ["operator.admin", "operator.approvals", "operator.pairing"]
        let payload = [
            "v2", deviceIdentity.deviceId, "openclaw-ios", "ui", "operator",
            scopes.joined(separator: ","),
            String(ts), token, nonce
        ].joined(separator: "|")
        
        let signature = deviceIdentity.sign(payload)
        
        DebugLog.log("[GW:\(self.name)] Signing: \(payload.prefix(100))...")
        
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
                "scopes": ["operator.admin", "operator.approvals", "operator.pairing"],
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
    case tlsRejected(String)
    
    var errorDescription: String? {
        switch self {
        case .timeout: return "Request timed out"
        case .rpcError(let msg): return msg
        case .tlsRejected(let msg): return "TLS certificate rejected: \(msg)"
        }
    }
}

// MARK: - TLS Delegate (Tailscale + Self-Signed Cert Support)

/// Handles TLS certificate validation for gateway WebSocket connections.
/// Supports:
/// - Standard CA-signed certificates (normal validation)
/// - Tailscale MagicDNS self-signed certificates (TOFU + pinning)
/// - Pre-pinned fingerprints (after initial trust)
final class GatewayTLSDelegate: NSObject, URLSessionDelegate, @unchecked Sendable {
    private let expectedFingerprint: String?
    private let allowTOFU: Bool
    private let stableID: String
    nonisolated(unsafe) private(set) var lastSeenFingerprint: String?
    
    init(expectedFingerprint: String?, allowTOFU: Bool, stableID: String) {
        self.expectedFingerprint = expectedFingerprint?.lowercased().filter(\.isHexDigit)
        self.allowTOFU = allowTOFU
        self.stableID = stableID
        super.init()
    }
    
    func urlSession(
        _ session: URLSession,
        didReceive challenge: URLAuthenticationChallenge,
        completionHandler: @escaping (URLSession.AuthChallengeDisposition, URLCredential?) -> Void
    ) {
        DebugLog.log("[TLS:\(self.stableID.prefix(8))] Auth challenge: \(challenge.protectionSpace.authenticationMethod) host=\(challenge.protectionSpace.host)")
        guard challenge.protectionSpace.authenticationMethod == NSURLAuthenticationMethodServerTrust,
              let trust = challenge.protectionSpace.serverTrust
        else {
            DebugLog.log("[TLS:\(self.stableID.prefix(8))] Not server trust challenge, using default handling")
            completionHandler(.performDefaultHandling, nil)
            return
        }
        
        // Extract the certificate fingerprint
        let fingerprint = Self.certificateFingerprint(trust)
        self.lastSeenFingerprint = fingerprint
        DebugLog.log("[TLS:\(self.stableID.prefix(8))] Cert fingerprint: \(fingerprint?.prefix(32) ?? "nil") expected: \(self.expectedFingerprint?.prefix(32) ?? "none") TOFU: \(self.allowTOFU)")
        
        // Case 1: We have an expected (pinned) fingerprint — verify it matches
        if let expected = expectedFingerprint, let fingerprint {
            if fingerprint == expected {
                // Pinned cert matches — trust it
                completionHandler(.useCredential, URLCredential(trust: trust))
            } else {
                // Fingerprint mismatch — possible MITM, reject
                completionHandler(.cancelAuthenticationChallenge, nil)
            }
            return
        }
        
        // Case 2: Try standard CA validation first
        var caError: CFError?
        let caValid = SecTrustEvaluateWithError(trust, &caError)
        DebugLog.log("[TLS:\(self.stableID.prefix(8))] CA validation: \(caValid) error: \(caError?.localizedDescription ?? "none")")
        if caValid {
            // Valid CA-signed cert (e.g., Let's Encrypt) — trust and optionally pin
            if let fingerprint {
                GatewayConnection.saveTLSFingerprint(fingerprint, stableID: stableID)
            }
            completionHandler(.useCredential, URLCredential(trust: trust))
            return
        }
        
        // Case 3: CA validation failed (self-signed, Tailscale MagicDNS, etc.)
        // If TOFU is allowed, accept and pin the fingerprint for future connections
        if allowTOFU, let fingerprint {
            GatewayConnection.saveTLSFingerprint(fingerprint, stableID: stableID)
            completionHandler(.useCredential, URLCredential(trust: trust))
            return
        }
        
        // No TOFU, no pin match, no CA trust — reject
        completionHandler(.cancelAuthenticationChallenge, nil)
    }
    
    /// Extract SHA-256 fingerprint of the leaf certificate
    private static func certificateFingerprint(_ trust: SecTrust) -> String? {
        guard let chain = SecTrustCopyCertificateChain(trust) as? [SecCertificate],
              let cert = chain.first
        else { return nil }
        let data = SecCertificateCopyData(cert) as Data
        let digest = SHA256.hash(data: data)
        return digest.map { String(format: "%02x", $0) }.joined()
    }
}
