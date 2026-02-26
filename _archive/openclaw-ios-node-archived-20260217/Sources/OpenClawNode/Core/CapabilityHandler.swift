import Foundation

/// Protocol that all capability handlers must conform to.
/// Each capability (camera, location, contacts, etc.) implements this.
public protocol CapabilityHandler {
    /// Unique capability name (e.g., "camera", "location", "shortcuts")
    var name: String { get }
    
    /// Available actions for this capability
    var actions: [String] { get }
    
    /// Execute an action with parameters, return result asynchronously
    func execute(action: String, params: [String: Any],
                completion: @escaping (Result<[String: Any], Error>) -> Void)
}

/// Standard errors for capability execution
public enum CapabilityError: LocalizedError {
    case unknownAction(String)
    case permissionDenied(String)
    case notAvailable(String)
    case invalidParams(String)
    case executionFailed(String)
    
    public var errorDescription: String? {
        switch self {
        case .unknownAction(let action): return "Unknown action: \(action)"
        case .permissionDenied(let cap): return "Permission denied for \(cap)"
        case .notAvailable(let cap): return "\(cap) not available on this device"
        case .invalidParams(let msg): return "Invalid parameters: \(msg)"
        case .executionFailed(let msg): return "Execution failed: \(msg)"
        }
    }
}
