#if os(iOS)
import CoreLocation

/// Location capability — get device location on demand.
public final class LocationCapability: NSObject, CapabilityHandler, CLLocationManagerDelegate {
    public let name = "location"
    public let actions = ["get", "watch"]
    
    private let manager = CLLocationManager()
    private var pendingCompletion: ((Result<[String: Any], Error>) -> Void)?
    
    public override init() {
        super.init()
        manager.delegate = self
        manager.desiredAccuracy = kCLLocationAccuracyBest
    }
    
    public func execute(action: String, params: [String: Any],
                       completion: @escaping (Result<[String: Any], Error>) -> Void) {
        switch action {
        case "get":
            getLocation(completion: completion)
        default:
            completion(.failure(CapabilityError.unknownAction(action)))
        }
    }
    
    private func getLocation(completion: @escaping (Result<[String: Any], Error>) -> Void) {
        let status = manager.authorizationStatus
        if status == .notDetermined {
            pendingCompletion = completion
            manager.requestWhenInUseAuthorization()
            return
        }
        guard status == .authorizedWhenInUse || status == .authorizedAlways else {
            completion(.failure(CapabilityError.permissionDenied("location")))
            return
        }
        pendingCompletion = completion
        manager.requestLocation()
    }
    
    public func locationManager(_ manager: CLLocationManager, didUpdateLocations locations: [CLLocation]) {
        guard let loc = locations.last else { return }
        pendingCompletion?(.success([
            "latitude": loc.coordinate.latitude,
            "longitude": loc.coordinate.longitude,
            "altitude": loc.altitude,
            "accuracy": loc.horizontalAccuracy,
            "timestamp": ISO8601DateFormatter().string(from: loc.timestamp)
        ]))
        pendingCompletion = nil
    }
    
    public func locationManager(_ manager: CLLocationManager, didFailWithError error: Error) {
        pendingCompletion?(.failure(error))
        pendingCompletion = nil
    }
    
    public func locationManagerDidChangeAuthorization(_ manager: CLLocationManager) {
        if pendingCompletion != nil && (manager.authorizationStatus == .authorizedWhenInUse || manager.authorizationStatus == .authorizedAlways) {
            manager.requestLocation()
        }
    }
}
#endif
