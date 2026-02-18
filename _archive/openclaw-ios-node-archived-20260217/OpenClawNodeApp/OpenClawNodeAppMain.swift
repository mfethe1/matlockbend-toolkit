import SwiftUI
import CryptoKit
import Foundation
import UIKit

@main
struct OpenClawNodeApp: App {
    @StateObject private var manager = NodeConnectionManager()
    @StateObject private var gatewayManager = GatewayManager()
    @Environment(\.scenePhase) private var scenePhase
    @State private var pendingPairing: PairingPayload?
    @State private var showPairingSheet = false
    
    var body: some Scene {
        WindowGroup {
            MainTabView()
                .environmentObject(manager)
                .environmentObject(gatewayManager)
                .onChange(of: scenePhase) { _, phase in
                    switch phase {
                    case .active:
                        // Reconnect node connection
                        if manager.status == .error || manager.status == .disconnected {
                            if !manager.gatewayURL.isEmpty {
                                manager.addLog("🔄 App foregrounded — reconnecting...")
                                manager.connect()
                            }
                        }
                        // Reconnect all gateway monitoring connections
                        gatewayManager.connectAll()
                    case .background:
                        manager.addLog("📱 App backgrounded — connections maintained")
                    default:
                        break
                    }
                }
                .onAppear {
                    DebugLog.log("App appeared, auto-connecting all gateways (\(gatewayManager.gateways.count) saved)")
                    DebugLog.log("Node URL: '\(manager.gatewayURL)' token: '\(manager.gatewayToken.prefix(8))...'")
                    gatewayManager.autoConnectAll()
                    
                    // Bridge: if NodeConnectionManager has a URL/token but GatewayManager has no gateways,
                    // auto-add the node's gateway to the Dashboard for monitoring
                    if gatewayManager.gateways.isEmpty && !manager.gatewayURL.isEmpty && !manager.gatewayToken.isEmpty {
                        DebugLog.log("Bridge: adding node's gateway to Dashboard monitoring")
                        gatewayManager.addGateway(
                            name: manager.displayName.isEmpty ? "My Gateway" : manager.displayName,
                            url: manager.gatewayURL,
                            token: manager.gatewayToken
                        )
                    }
                    
                    // Bridge: wire up chat event callbacks from all gateway connections
                    for gw in gatewayManager.gateways {
                        gw.onChatEvent = { [weak manager] text, sessionKey, agentName, _ in
                            guard let manager else { return }
                            let msg = ChatMessage(text: text, isFromUser: false, agentName: agentName)
                            DispatchQueue.main.async {
                                manager.chatMessages.append(msg)
                            }
                        }
                    }
                }
                .onOpenURL { url in
                    // Handle openclaw:// deep links (from Telegram, QR codes, etc.)
                    DebugLog.log("onOpenURL fired: \(url.absoluteString)")
                    manager.addLog("🔗 Deep link: \(url.absoluteString)")
                    if let payload = DeepLinkHandler.parse(url) {
                        DebugLog.log("Parsed payload: url=\(payload.url) token=\(payload.token?.prefix(8) ?? "nil")... name=\(payload.name)")
                        // Auto-connect immediately (user already initiated via Telegram/Safari)
                        let token = payload.token ?? ""
                        gatewayManager.addGateway(
                            name: payload.name,
                            url: payload.url,
                            token: token
                        )
                        manager.gatewayURL = payload.url
                        manager.gatewayToken = token
                        manager.disconnect()
                        DispatchQueue.main.asyncAfter(deadline: .now() + 0.5) {
                            manager.connect()
                        }
                        manager.addLog("✅ Auto-paired via deep link: \(payload.name)")
                        DebugLog.log("Auto-paired: \(payload.name) at \(payload.url)")
                    } else {
                        manager.addLog("⚠️ Unrecognized deep link", isError: true)
                        DebugLog.log("Failed to parse deep link: \(url.absoluteString)")
                    }
                }
        }
    }
}

struct MainTabView: View {
    @EnvironmentObject var manager: NodeConnectionManager
    @EnvironmentObject var gatewayManager: GatewayManager
    
    var body: some View {
        TabView {
            NavigationStack {
                DashboardView()
            }
            .tabItem {
                Label("Dashboard", systemImage: "square.grid.2x2.fill")
            }
            
            NavigationStack {
                SessionsView()
            }
            .tabItem {
                Label("Sessions", systemImage: "bubble.left.and.bubble.right.fill")
            }
            
            NavigationStack {
                ChatView()
            }
            .tabItem {
                Label("Chat", systemImage: "message.fill")
            }
            
            NavigationStack {
                CronView()
            }
            .tabItem {
                Label("Cron", systemImage: "clock.arrow.circlepath")
            }
            
            NavigationStack {
                NodeSetupScreen()
            }
            .tabItem {
                Label("Settings", systemImage: "gear")
            }
        }
    }
}

// MARK: - Device Identity (Ed25519)

struct DeviceIdentity {
    let privateKey: Curve25519.Signing.PrivateKey
    let publicKey: Curve25519.Signing.PublicKey
    let publicKeyBase64Url: String
    let deviceId: String // sha256 hex of raw public key
    
    init() {
        // Load or create persisted keypair (Keychain for security, UserDefaults fallback for migration)
        let tag = "ai.openclaw.node.devicekey"
        let keychainKey = "deviceSigningKey"
        
        // Try Keychain first
        if let keychainData = KeychainHelper.load(key: keychainKey)?.data(using: .utf8),
           let rawData = Data(base64Encoded: keychainData) {
            do {
                self.privateKey = try Curve25519.Signing.PrivateKey(rawRepresentation: rawData)
            } catch {
                self.privateKey = Curve25519.Signing.PrivateKey()
                KeychainHelper.save(key: keychainKey, value: self.privateKey.rawRepresentation.base64EncodedString())
            }
        }
        // Migrate from UserDefaults if exists
        else if let savedKeyData = UserDefaults.standard.data(forKey: tag) {
            do {
                self.privateKey = try Curve25519.Signing.PrivateKey(rawRepresentation: savedKeyData)
                // Migrate to Keychain
                KeychainHelper.save(key: keychainKey, value: savedKeyData.base64EncodedString())
                UserDefaults.standard.removeObject(forKey: tag) // Clean up
            } catch {
                self.privateKey = Curve25519.Signing.PrivateKey()
                KeychainHelper.save(key: keychainKey, value: self.privateKey.rawRepresentation.base64EncodedString())
            }
        } else {
            self.privateKey = Curve25519.Signing.PrivateKey()
            KeychainHelper.save(key: keychainKey, value: self.privateKey.rawRepresentation.base64EncodedString())
        }
        
        self.publicKey = self.privateKey.publicKey
        let rawPubKey = self.publicKey.rawRepresentation
        
        // Base64url encode (no padding)
        self.publicKeyBase64Url = rawPubKey.base64EncodedString()
            .replacingOccurrences(of: "+", with: "-")
            .replacingOccurrences(of: "/", with: "_")
            .replacingOccurrences(of: "=", with: "")
        
        // Device ID = sha256 hex of raw public key bytes
        let hash = SHA256.hash(data: rawPubKey)
        self.deviceId = hash.map { String(format: "%02x", $0) }.joined()
    }
    
    func sign(_ message: String) -> String {
        let data = Data(message.utf8)
        guard let signature = try? privateKey.signature(for: data) else { return "" }
        // Gateway expects base64url encoding (no padding)
        return Data(signature).base64EncodedString()
            .replacingOccurrences(of: "+", with: "-")
            .replacingOccurrences(of: "/", with: "_")
            .replacingOccurrences(of: "=", with: "")
    }
}

// MARK: - Connection Manager

class NodeConnectionManager: ObservableObject, @unchecked Sendable {
    @Published var status: ConnectionStatus = .disconnected
    @Published var gatewayURL: String {
        didSet { UserDefaults.standard.set(gatewayURL, forKey: "gatewayURL") }
    }
    @Published var gatewayToken: String {
        didSet {
            DebugLog.log("[NODE] gatewayToken updated (len=\(gatewayToken.count)). Saving to Keychain...")
            KeychainHelper.save(key: "gatewayToken", value: gatewayToken)
        }
    }
    @Published var displayName: String {
        didSet { UserDefaults.standard.set(displayName, forKey: "displayName") }
    }
    @Published var capabilities: [String] = ["camera", "location", "contacts", "shortcuts", "device", "health"]
    @Published var logs: [LogEntry] = []
    @Published var chatMessages: [ChatMessage] = []
    
    private var webSocket: URLSessionWebSocketTask?
    private var session: URLSession?
    private var pingTimer: Timer?
    let deviceIdentity = DeviceIdentity()
    
    // Capability handlers
    let locationHandler = LocationHandler()
    let contactsHandler = ContactsHandler()
    let cameraHandler = CameraHandler()
    let deviceHandler = DeviceHandler()
    let healthHandler = HealthHandler()
    
    enum ConnectionStatus: String {
        case disconnected = "Disconnected"
        case connecting = "Connecting..."
        case connected = "Connected"
        case waitingApproval = "Waiting for Approval"
        case paired = "Paired ✅"
        case error = "Error"
    }
    
    struct LogEntry: Identifiable {
        let id = UUID()
        let timestamp = Date()
        let message: String
        let isError: Bool
    }
    
    private var reconnectTimer: Timer?
    private var reconnectAttempts = 0
    private let maxReconnectAttempts = 10
    
    init() {
        self.gatewayURL = UserDefaults.standard.string(forKey: "gatewayURL") ?? ""
        self.gatewayToken = KeychainHelper.load(key: "gatewayToken") ?? UserDefaults.standard.string(forKey: "gatewayToken") ?? ""
        self.displayName = UserDefaults.standard.string(forKey: "displayName") ?? "\(UIDevice.current.name)"
        
        // Auto-connect on launch if configured
        DebugLog.log("[NODE] Init: URL='\(self.gatewayURL)' token.count=\(self.gatewayToken.count)")
        DispatchQueue.main.asyncAfter(deadline: .now() + 0.5) { [weak self] in
            guard let self else { return }
            DebugLog.log("[NODE] Auto-connect check: URL='\(self.gatewayURL)' token.count=\(self.gatewayToken.count)")
            guard !self.gatewayURL.isEmpty, !self.gatewayToken.isEmpty else {
                DebugLog.log("[NODE] Auto-connect skipped: URL or token empty")
                return
            }
            self.addLog("🔄 Auto-connecting on launch...")
            DebugLog.log("[NODE] Auto-connecting...")
            self.connect()
        }
    }
    
    private var tlsDelegate: GatewayTLSDelegate?
    
    func connect() {
        guard !gatewayURL.isEmpty else {
            addLog("Gateway URL is empty — enter your gateway address", isError: true)
            DebugLog.log("[NODE] connect() — URL is empty, aborting")
            return
        }
        guard !gatewayToken.isEmpty else {
            addLog("Gateway token is empty — enter your token from openclaw.json", isError: true)
            DebugLog.log("[NODE] connect() — token is empty, aborting")
            return
        }
        
        DebugLog.log("[NODE] connect() called with URL=\(gatewayURL.prefix(60)) token=\(gatewayToken.prefix(8))...")
        
        // Cancel any existing connection first
        webSocket?.cancel(with: .goingAway, reason: nil)
        session?.invalidateAndCancel()
        webSocket = nil
        session = nil
        tlsDelegate = nil
        pingTimer?.invalidate()
        
        var urlString = gatewayURL.trimmingCharacters(in: .whitespacesAndNewlines)
        if urlString.hasSuffix("/") { urlString = String(urlString.dropLast()) }
        
        // Use the same URL normalization as GatewayConnection (Tailscale .ts.net support)
        guard let url = GatewayConnection.normalizeURL(urlString) else {
            addLog("Invalid URL: \(urlString)", isError: true)
            DebugLog.log("[NODE] Invalid URL after normalization: \(urlString)")
            return
        }
        
        status = .connecting
        addLog("Connecting to \(url.absoluteString)...")
        addLog("Device ID: \(deviceIdentity.deviceId.prefix(16))...")
        DebugLog.log("[NODE] Normalized URL: \(url.absoluteString)")
        
        let config = URLSessionConfiguration.default
        config.waitsForConnectivity = true
        
        let useTLS = url.scheme == "wss"
        if useTLS {
            let stableID = "node-\(deviceIdentity.deviceId.prefix(16))"
            let storedFP = GatewayConnection.loadTLSFingerprint(stableID: stableID)
            let delegate = GatewayTLSDelegate(
                expectedFingerprint: storedFP,
                allowTOFU: storedFP == nil,
                stableID: stableID
            )
            self.tlsDelegate = delegate
            session = URLSession(configuration: config, delegate: delegate, delegateQueue: nil)
            addLog("🔒 TLS enabled\(storedFP != nil ? " (pinned)" : " (TOFU)")")
        } else {
            session = URLSession(configuration: config)
        }
        
        webSocket = session?.webSocketTask(with: url)
        webSocket?.maximumMessageSize = 16 * 1024 * 1024
        DebugLog.log("[NODE] WebSocket task created, resuming...")
        webSocket?.resume()
        DebugLog.log("[NODE] WebSocket resumed, listening for messages...")
        
        listenForMessages()
        startPingTimer()
    }
    
    func disconnect() {
        pingTimer?.invalidate()
        pingTimer = nil
        webSocket?.cancel(with: .goingAway, reason: nil)
        webSocket = nil
        session?.invalidateAndCancel()
        session = nil
        tlsDelegate = nil
        DispatchQueue.main.async { self.status = .disconnected }
        addLog("Disconnected")
    }
    
    private func sendConnectRequest(nonce: String) {
        let ts = Int(Date().timeIntervalSince1970 * 1000)
        
        // Build v2 signing payload: v2|deviceId|clientId|clientMode|role|scopes|signedAtMs|token|nonce
        // CRITICAL: clientId and clientMode MUST match what's sent in connect params
        let payload = [
            "v2",
            deviceIdentity.deviceId,
            "openclaw-ios",  // clientId — must match client.id in params
            "node",          // clientMode — must match client.mode in params
            "node",          // role — must match role in params
            "",              // scopes (empty for node)
            String(ts),
            gatewayToken,
            nonce
        ].joined(separator: "|")
        
        let signature = deviceIdentity.sign(payload)
        
        DebugLog.log("[NODE] Signing payload: \(payload)")
        DebugLog.log("[NODE] Device ID: \(deviceIdentity.deviceId.prefix(16))...")
        DebugLog.log("[NODE] Public key: \(deviceIdentity.publicKeyBase64Url.prefix(20))...")
        DebugLog.log("[NODE] Signature: \(signature.prefix(20))...")
        addLog("🔏 Signing: clientId=openclaw-ios mode=node role=node")
        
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
                    "mode": "node"
                ],
                "role": "node",
                "scopes": [] as [String],
                "caps": capabilities,
                "commands": ["camera.snap", "location.get", "contacts.search", "device.info",
                             "health.glucose", "health.insulin", "health.heart_rate", "health.summary", "health.authorize"],
                "permissions": ["camera.capture": true, "health.read": true],
                "auth": ["token": gatewayToken],
                "locale": Locale.current.identifier,
                "userAgent": "openclaw-ios/1.0.0",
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
        addLog("Sent v2 connect (signed)")
    }
    
    private func sendJSON(_ dict: [String: Any]) {
        guard let data = try? JSONSerialization.data(withJSONObject: dict),
              let str = String(data: data, encoding: .utf8) else {
            addLog("Failed to serialize JSON", isError: true)
            return
        }
        webSocket?.send(.string(str)) { [weak self] error in
            if let error {
                DispatchQueue.main.async {
                    self?.addLog("Send error: \(error.localizedDescription)", isError: true)
                }
            }
        }
    }
    
    private func listenForMessages() {
        webSocket?.receive { [weak self] result in
            guard let self else { return }
            switch result {
            case .success(let message):
                switch message {
                case .string(let text):
                    DebugLog.log("[NODE] WS recv: \(text.prefix(200))")
                    self.handleMessage(text)
                case .data(let data):
                    DebugLog.log("[NODE] WS recv data: \(data.count) bytes")
                    if let text = String(data: data, encoding: .utf8) {
                        self.handleMessage(text)
                    }
                @unknown default:
                    break
                }
                self.listenForMessages()
            case .failure(let error):
                DebugLog.log("[NODE] WS ERROR: \(error.localizedDescription) (\(error))")
                DispatchQueue.main.async {
                    self.addLog("WebSocket error: \(error.localizedDescription)", isError: true)
                    self.status = .error
                    self.scheduleReconnect()
                }
            }
        }
    }
    
    private func handleMessage(_ text: String) {
        guard let data = text.data(using: .utf8),
              let json = try? JSONSerialization.jsonObject(with: data) as? [String: Any] else {
            addLog("← (unparseable): \(text.prefix(100))", isError: false)
            return
        }
        
        let type = json["type"] as? String ?? ""
        let event = json["event"] as? String ?? ""
        
        DispatchQueue.main.async {
            switch type {
            case "event":
                self.handleEvent(event: event, json: json)
                
            case "res":
                let ok = json["ok"] as? Bool ?? false
                DebugLog.log("[NODE] Response ok=\(ok) payload=\(String(describing: json["payload"]).prefix(300)) error=\(String(describing: json["error"]).prefix(200))")
                if ok {
                    if let payload = json["payload"] as? [String: Any],
                       let payloadType = payload["type"] as? String,
                       payloadType == "hello-ok" {
                        self.addLog("✅ Connected and paired! (protocol 3)")
                        self.status = .paired
                        self.reconnectAttempts = 0
                        self.reconnectTimer?.invalidate()
                        
                        // Store device token for future auth (avoids re-pairing)
                        if let auth = payload["auth"] as? [String: Any],
                           let deviceToken = auth["deviceToken"] as? String {
                            self.addLog("🔑 Device token saved")
                            KeychainHelper.save(key: "deviceToken", value: deviceToken)
                            DebugLog.log("[NODE] Device token stored: \(deviceToken.prefix(16))...")
                        }
                    } else {
                        self.addLog("← res OK: \(text.prefix(200))")
                    }
                } else {
                    let error = json["error"] as? [String: Any]
                    let errorCode = error?["code"] as? String ?? ""
                    let message = error?["message"] as? String ?? "unknown error"
                    self.addLog("← ERROR: \(message) (\(errorCode))", isError: true)
                    DebugLog.log("[NODE] Connect error: code=\(errorCode) message=\(message)")
                    
                    if errorCode == "NOT_PAIRED" || message.contains("pairing") {
                        self.status = .waitingApproval
                        // Extract request ID for display
                        if let details = error?["details"] as? [String: Any],
                           let requestId = details["requestId"] as? String {
                            self.addLog("⏳ Pairing pending — approve on gateway or via Telegram")
                            self.addLog("📋 Request: \(requestId.prefix(12))...")
                            DebugLog.log("[NODE] Pairing request: \(requestId)")
                            // Keep reconnecting — gateway will accept once approved
                            self.scheduleReconnect()
                        }
                    } else if message.contains("signature") {
                        self.status = .error
                        self.addLog("🔐 Signature rejected — device key may have changed", isError: true)
                    } else {
                        self.status = .error
                    }
                }
                
            case "req":
                // Gateway invoking a command on us
                let method = json["method"] as? String ?? ""
                let reqId = json["id"] as? String
                self.addLog("← req: \(method)")
                self.handleInvoke(method: method, params: json["params"] as? [String: Any] ?? [:], requestId: reqId)
                
            default:
                self.addLog("← \(type): \(text.prefix(150))")
            }
        }
    }
    
    private func handleEvent(event: String, json: [String: Any]) {
        switch event {
        case "connect.challenge":
            if let payload = json["payload"] as? [String: Any],
               let nonce = payload["nonce"] as? String {
                addLog("← challenge (nonce: \(nonce.prefix(8))...)")
                sendConnectRequest(nonce: nonce)
            }
            
        case "pairing.required", "pairing.pending":
            addLog("⏳ Pairing required — run `openclaw devices approve` on gateway")
            status = .waitingApproval
            
        case "pairing.approved":
            addLog("✅ Pairing approved!")
            status = .paired
            
        case "health":
            break // silent
            
        case "chat":
            if let payload = json["payload"] as? [String: Any] {
                handleChatEvent(payload: payload)
            }
            
        case "agent":
            // Stream events — could show typing indicator
            break
            
        case "voicewake.changed":
            addLog("← voice wake triggers updated")
            
        default:
            addLog("← event: \(event)")
        }
    }
    
    private func handleInvoke(method: String, params: [String: Any], requestId: String?) {
        addLog("Handling invoke: \(method)")
        
        switch method {
        case "location.get":
            locationHandler.requestLocation { [weak self] result in
                self?.sendInvokeResult(requestId: requestId, result: result)
                self?.addLog("📍 Location sent: \(result["latitude"] ?? result["error"] ?? "?")")
            }
            
        case "camera.snap":
            let facing = params["facing"] as? String ?? "back"
            cameraHandler.capturePhoto(facing: facing) { [weak self] result in
                self?.sendInvokeResult(requestId: requestId, result: result)
                self?.addLog("📸 Photo captured: \(result["ok"] ?? result["error"] ?? "?")")
            }
            
        case "contacts.search":
            let query = params["query"] as? String ?? params["name"] as? String ?? ""
            contactsHandler.searchContacts(query: query) { [weak self] result in
                self?.sendInvokeResult(requestId: requestId, result: result)
                self?.addLog("👥 Contacts: \(result["count"] ?? result["error"] ?? "?")")
            }
            
        case "device.info":
            let info = deviceHandler.getInfo()
            sendInvokeResult(requestId: requestId, result: info)
            addLog("📱 Device info sent")
            
        case "health.glucose", "health.blood_glucose":
            let hours = params["hours"] as? Int ?? 4
            healthHandler.getBloodGlucose(hours: hours) { [weak self] result in
                self?.sendInvokeResult(requestId: requestId, result: result)
                self?.addLog("🩸 Blood glucose data sent")
            }
            
        case "health.insulin":
            let hours = params["hours"] as? Int ?? 4
            healthHandler.getInsulinDelivery(hours: hours) { [weak self] result in
                self?.sendInvokeResult(requestId: requestId, result: result)
                self?.addLog("💉 Insulin delivery data sent")
            }
            
        case "health.heart_rate":
            let minutes = params["minutes"] as? Int ?? 30
            healthHandler.getHeartRate(minutes: minutes) { [weak self] result in
                self?.sendInvokeResult(requestId: requestId, result: result)
                self?.addLog("❤️ Heart rate data sent")
            }
            
        case "health.summary":
            healthHandler.getHealthSummary { [weak self] result in
                self?.sendInvokeResult(requestId: requestId, result: result)
                self?.addLog("🏥 Health summary sent")
            }
            
        case "health.authorize":
            healthHandler.requestAuthorization { [weak self] success in
                self?.sendInvokeResult(requestId: requestId, result: ["authorized": success])
                self?.addLog("🏥 Health auth: \(success ? "granted" : "denied")")
            }
            
        default:
            sendInvokeResult(requestId: requestId, result: ["error": "Unknown method: \(method)"])
            addLog("❓ Unknown method: \(method)", isError: true)
        }
    }
    
    private func sendInvokeResult(requestId: String?, result: [String: Any]) {
        var response: [String: Any] = [
            "type": "res",
            "ok": result["error"] == nil,
            "payload": result
        ]
        if let rid = requestId {
            response["id"] = rid
        }
        sendJSON(response)
    }
    
    // MARK: - Reconnect
    
    private func scheduleReconnect() {
        guard reconnectAttempts < maxReconnectAttempts else {
            addLog("❌ Max reconnect attempts reached (\(maxReconnectAttempts))", isError: true)
            return
        }
        
        reconnectAttempts += 1
        let delay = min(Double(reconnectAttempts) * 2.0, 30.0) // exponential backoff, max 30s
        addLog("🔄 Reconnecting in \(Int(delay))s (attempt \(reconnectAttempts)/\(maxReconnectAttempts))...")
        
        reconnectTimer?.invalidate()
        reconnectTimer = Timer.scheduledTimer(withTimeInterval: delay, repeats: false) { [weak self] _ in
            guard let self, !self.gatewayURL.isEmpty else { return }
            self.connect()
        }
    }
    
    // MARK: - Chat
    
    func sendChatMessage(_ text: String) {
        let msg = ChatMessage(text: text, isFromUser: true)
        DispatchQueue.main.async {
            self.chatMessages.append(msg)
        }
        
        // Send as chat.send with required idempotencyKey
        let chatReq: [String: Any] = [
            "type": "req",
            "id": UUID().uuidString,
            "method": "chat.send",
            "params": [
                "message": text,
                "sessionKey": "agent:main",
                "idempotencyKey": UUID().uuidString,
                "deliver": true
            ] as [String: Any]
        ]
        sendJSON(chatReq)
        addLog("💬 Sent chat: \(text.prefix(50))")
    }
    
    private func handleChatEvent(payload: [String: Any]) {
        // Extract assistant message from chat event
        guard let message = payload["message"] as? [String: Any],
              let role = message["role"] as? String,
              role == "assistant" else { return }
        
        // Get text content
        var text = ""
        if let content = message["content"] as? [[String: Any]] {
            for part in content {
                if let t = part["text"] as? String {
                    text += t
                }
            }
        } else if let content = message["content"] as? String {
            text = content
        }
        
        guard !text.isEmpty else { return }
        
        let state = payload["state"] as? String ?? ""
        
        // Only add on "final" or "complete" to avoid duplicates from streaming
        if state == "final" || state == "complete" || state == "" {
            let sessionKey = payload["sessionKey"] as? String ?? ""
            let agentName = sessionKey.contains("main") ? "Macklemore" : "Agent"
            
            DispatchQueue.main.async {
                let chatMsg = ChatMessage(text: text, isFromUser: false, agentName: agentName)
                self.chatMessages.append(chatMsg)
            }
            addLog("💬 Received: \(text.prefix(50))...")
        }
    }
    
    private func startPingTimer() {
        pingTimer?.invalidate()
        pingTimer = Timer.scheduledTimer(withTimeInterval: 30, repeats: true) { [weak self] _ in
            self?.webSocket?.sendPing { error in
                if let error {
                    DispatchQueue.main.async {
                        self?.addLog("Ping failed: \(error.localizedDescription)", isError: true)
                    }
                }
            }
        }
    }
    
    func addLog(_ message: String, isError: Bool = false) {
        let entry = LogEntry(message: message, isError: isError)
        if Thread.isMainThread {
            logs.insert(entry, at: 0)
            if logs.count > 200 { logs.removeLast() }
        } else {
            DispatchQueue.main.async { [weak self] in
                self?.logs.insert(entry, at: 0)
                if (self?.logs.count ?? 0) > 200 { self?.logs.removeLast() }
            }
        }
    }
}
