import Foundation
#if canImport(UIKit)
import UIKit
#endif

/// Manages the persistent WebSocket connection to the OpenClaw gateway.
/// This is the heart of the iOS node — maintains pairing, handles commands,
/// routes them to capabilities, and returns results.
public final class NodeConnection: NSObject, ObservableObject {
    
    public enum ConnectionState: String {
        case disconnected, connecting, connected, paired
    }
    
    @Published public var state: ConnectionState = .disconnected
    @Published public var lastError: String?
    
    private var webSocket: URLSessionWebSocketTask?
    private var session: URLSession?
    private var gatewayURL: URL?
    private var pairingToken: String?
    private var nodeId: String?
    private var capabilities: [String: CapabilityHandler] = [:]
    
    // Reconnect
    private var reconnectAttempts = 0
    private let maxReconnectDelay: TimeInterval = 60
    
    public override init() {
        super.init()
        self.nodeId = loadOrCreateNodeId()
    }
    
    // MARK: - Public API
    
    /// Register a capability handler (camera, location, etc.)
    public func register(capability name: String, handler: CapabilityHandler) {
        capabilities[name] = handler
    }
    
    /// Connect to the OpenClaw gateway
    public func connect(gatewayURL: URL, token: String) {
        self.gatewayURL = gatewayURL
        self.pairingToken = token
        state = .connecting
        
        let config = URLSessionConfiguration.default
        session = URLSession(configuration: config, delegate: self, delegateQueue: .main)
        
        var request = URLRequest(url: gatewayURL)
        request.setValue(token, forHTTPHeaderField: "Authorization")
        request.setValue(nodeId, forHTTPHeaderField: "X-Node-Id")
        request.setValue("ios", forHTTPHeaderField: "X-Node-Platform")
        
        webSocket = session?.webSocketTask(with: request)
        webSocket?.resume()
        
        listenForMessages()
        sendHandshake()
    }
    
    /// Disconnect cleanly
    public func disconnect() {
        webSocket?.cancel(with: .goingAway, reason: nil)
        state = .disconnected
        reconnectAttempts = 0
    }
    
    // MARK: - Handshake
    
    private func sendHandshake() {
        let caps = Array(capabilities.keys)
        let handshake: [String: Any] = [
            "type": "node.handshake",
            "nodeId": nodeId ?? "unknown",
            "platform": "ios",
            "version": "1.0.0",
            "capabilities": caps,
            "deviceName": deviceName()
        ]
        send(json: handshake)
    }
    
    // MARK: - Message Loop
    
    private func listenForMessages() {
        webSocket?.receive { [weak self] result in
            switch result {
            case .success(let message):
                switch message {
                case .string(let text):
                    self?.handleMessage(text)
                case .data(let data):
                    if let text = String(data: data, encoding: .utf8) {
                        self?.handleMessage(text)
                    }
                @unknown default:
                    break
                }
                // Continue listening
                self?.listenForMessages()
                
            case .failure(let error):
                self?.lastError = error.localizedDescription
                self?.state = .disconnected
                self?.scheduleReconnect()
            }
        }
    }
    
    private func handleMessage(_ text: String) {
        guard let data = text.data(using: .utf8),
              let json = try? JSONSerialization.jsonObject(with: data) as? [String: Any],
              let type = json["type"] as? String else { return }
        
        switch type {
        case "node.paired":
            state = .paired
            reconnectAttempts = 0
            
        case "node.command":
            handleCommand(json)
            
        case "node.ping":
            send(json: ["type": "node.pong", "nodeId": nodeId ?? ""])
            
        default:
            break
        }
    }
    
    // MARK: - Command Routing
    
    private func handleCommand(_ json: [String: Any]) {
        guard let commandId = json["commandId"] as? String,
              let capability = json["capability"] as? String,
              let action = json["action"] as? String else { return }
        
        let params = json["params"] as? [String: Any] ?? [:]
        
        guard let handler = capabilities[capability] else {
            sendResult(commandId: commandId, error: "Capability '\(capability)' not available")
            return
        }
        
        handler.execute(action: action, params: params) { [weak self] result in
            switch result {
            case .success(let response):
                self?.sendResult(commandId: commandId, data: response)
            case .failure(let error):
                self?.sendResult(commandId: commandId, error: error.localizedDescription)
            }
        }
    }
    
    private func sendResult(commandId: String, data: [String: Any]? = nil, error: String? = nil) {
        var response: [String: Any] = [
            "type": "node.result",
            "commandId": commandId,
            "nodeId": nodeId ?? ""
        ]
        if let data = data { response["data"] = data }
        if let error = error { response["error"] = error }
        send(json: response)
    }
    
    // MARK: - Transport
    
    private func send(json: [String: Any]) {
        guard let data = try? JSONSerialization.data(withJSONObject: json),
              let text = String(data: data, encoding: .utf8) else { return }
        webSocket?.send(.string(text)) { _ in }
    }
    
    // MARK: - Reconnect
    
    private func scheduleReconnect() {
        reconnectAttempts += 1
        let delay = min(pow(2.0, Double(reconnectAttempts)), maxReconnectDelay)
        DispatchQueue.main.asyncAfter(deadline: .now() + delay) { [weak self] in
            guard let self = self, self.state == .disconnected,
                  let url = self.gatewayURL, let token = self.pairingToken else { return }
            self.connect(gatewayURL: url, token: token)
        }
    }
    
    // MARK: - Helpers
    
    private func loadOrCreateNodeId() -> String {
        let key = "com.openclaw.node.id"
        if let existing = UserDefaults.standard.string(forKey: key) {
            return existing
        }
        let newId = UUID().uuidString.lowercased()
        UserDefaults.standard.set(newId, forKey: key)
        return newId
    }
    
    private func deviceName() -> String {
        #if canImport(UIKit)
        return UIDevice.current.name
        #else
        return Host.current().localizedName ?? "Mac"
        #endif
    }
}

// MARK: - URLSessionWebSocketDelegate

extension NodeConnection: URLSessionWebSocketDelegate {
    public func urlSession(_ session: URLSession, webSocketTask: URLSessionWebSocketTask,
                          didOpenWithProtocol protocol: String?) {
        state = .connected
    }
    
    public func urlSession(_ session: URLSession, webSocketTask: URLSessionWebSocketTask,
                          didCloseWith closeCode: URLSessionWebSocketTask.CloseCode, reason: Data?) {
        state = .disconnected
        scheduleReconnect()
    }
}
