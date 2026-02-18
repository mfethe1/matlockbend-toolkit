#if os(iOS)
import UIKit

/// Shortcuts capability — run any Siri Shortcut by name.
/// This bridges agents to the full iOS automation layer.
public final class ShortcutsCapability: CapabilityHandler {
    public let name = "shortcuts"
    public let actions = ["run", "list"]
    
    public init() {}
    
    public func execute(action: String, params: [String: Any],
                       completion: @escaping (Result<[String: Any], Error>) -> Void) {
        switch action {
        case "run":
            guard let shortcutName = params["name"] as? String else {
                completion(.failure(CapabilityError.invalidParams("Missing 'name'")))
                return
            }
            runShortcut(name: shortcutName, input: params["input"] as? String, completion: completion)
            
        default:
            completion(.failure(CapabilityError.unknownAction(action)))
        }
    }
    
    private func runShortcut(name: String, input: String?,
                            completion: @escaping (Result<[String: Any], Error>) -> Void) {
        var urlString = "shortcuts://run-shortcut?name=\(name.addingPercentEncoding(withAllowedCharacters: .urlQueryAllowed) ?? name)"
        if let input = input {
            urlString += "&input=text&text=\(input.addingPercentEncoding(withAllowedCharacters: .urlQueryAllowed) ?? input)"
        }
        
        guard let url = URL(string: urlString) else {
            completion(.failure(CapabilityError.invalidParams("Invalid shortcut name")))
            return
        }
        
        DispatchQueue.main.async {
            UIApplication.shared.open(url) { success in
                if success {
                    completion(.success(["executed": true, "shortcut": name]))
                } else {
                    completion(.failure(CapabilityError.executionFailed("Could not open shortcut: \(name)")))
                }
            }
        }
    }
}
#endif
