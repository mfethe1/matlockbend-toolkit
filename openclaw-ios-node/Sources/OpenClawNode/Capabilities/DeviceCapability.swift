#if os(iOS)
import UIKit
import AVFoundation

/// Device info capability — battery, connectivity, screen, clipboard.
public final class DeviceCapability: CapabilityHandler {
    public let name = "device"
    public let actions = ["info", "clipboard_read", "clipboard_write", "haptic", "torch"]
    
    public init() {
        UIDevice.current.isBatteryMonitoringEnabled = true
    }
    
    public func execute(action: String, params: [String: Any],
                       completion: @escaping (Result<[String: Any], Error>) -> Void) {
        switch action {
        case "info":
            let device = UIDevice.current
            completion(.success([
                "name": device.name,
                "model": device.model,
                "systemVersion": device.systemVersion,
                "batteryLevel": device.batteryLevel,
                "batteryState": batteryStateString(device.batteryState),
                "orientation": orientationString(device.orientation)
            ]))
            
        case "clipboard_read":
            let text = UIPasteboard.general.string ?? ""
            completion(.success(["text": text]))
            
        case "clipboard_write":
            guard let text = params["text"] as? String else {
                completion(.failure(CapabilityError.invalidParams("Missing 'text'")))
                return
            }
            UIPasteboard.general.string = text
            completion(.success(["written": true]))
            
        case "haptic":
            let style = params["style"] as? String ?? "medium"
            triggerHaptic(style: style)
            completion(.success(["triggered": true]))
            
        case "torch":
            let on = params["on"] as? Bool ?? true
            toggleTorch(on: on, completion: completion)
            
        default:
            completion(.failure(CapabilityError.unknownAction(action)))
        }
    }
    
    private func batteryStateString(_ state: UIDevice.BatteryState) -> String {
        switch state {
        case .charging: return "charging"
        case .full: return "full"
        case .unplugged: return "unplugged"
        default: return "unknown"
        }
    }
    
    private func orientationString(_ orientation: UIDeviceOrientation) -> String {
        switch orientation {
        case .portrait: return "portrait"
        case .landscapeLeft, .landscapeRight: return "landscape"
        case .faceUp: return "faceUp"
        case .faceDown: return "faceDown"
        default: return "unknown"
        }
    }
    
    private func triggerHaptic(style: String) {
        let impact: UIImpactFeedbackGenerator.FeedbackStyle
        switch style {
        case "light": impact = .light
        case "heavy": impact = .heavy
        case "rigid": impact = .rigid
        default: impact = .medium
        }
        UIImpactFeedbackGenerator(style: impact).impactOccurred()
    }
    
    private func toggleTorch(on: Bool, completion: @escaping (Result<[String: Any], Error>) -> Void) {
        guard let device = AVCaptureDevice.default(for: .video), device.hasTorch else {
            completion(.failure(CapabilityError.notAvailable("torch")))
            return
        }
        do {
            try device.lockForConfiguration()
            device.torchMode = on ? .on : .off
            device.unlockForConfiguration()
            completion(.success(["torch": on ? "on" : "off"]))
        } catch {
            completion(.failure(error))
        }
    }
}
#endif
