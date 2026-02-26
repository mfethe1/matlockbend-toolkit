import Foundation
import CoreLocation
import Contacts
import AVFoundation
import UIKit

// MARK: - Location Handler

class LocationHandler: NSObject, CLLocationManagerDelegate {
    private let manager = CLLocationManager()
    private var completion: (([String: Any]) -> Void)?
    
    override init() {
        super.init()
        manager.delegate = self
        manager.desiredAccuracy = kCLLocationAccuracyBest
    }
    
    func requestLocation(completion: @escaping ([String: Any]) -> Void) {
        self.completion = completion
        
        let status = manager.authorizationStatus
        if status == .notDetermined {
            manager.requestWhenInUseAuthorization()
            // Will fire locationManagerDidChangeAuthorization, then we request
            return
        }
        
        guard status == .authorizedWhenInUse || status == .authorizedAlways else {
            completion(["error": "Location permission denied (status: \(status.rawValue))"])
            return
        }
        
        manager.requestLocation()
    }
    
    func locationManager(_ manager: CLLocationManager, didUpdateLocations locations: [CLLocation]) {
        guard let loc = locations.last else {
            completion?(["error": "No location available"])
            completion = nil
            return
        }
        
        let result: [String: Any] = [
            "latitude": loc.coordinate.latitude,
            "longitude": loc.coordinate.longitude,
            "altitude": loc.altitude,
            "accuracy": loc.horizontalAccuracy,
            "timestamp": ISO8601DateFormatter().string(from: loc.timestamp),
            "speed": loc.speed,
            "course": loc.course
        ]
        completion?(result)
        completion = nil
    }
    
    func locationManager(_ manager: CLLocationManager, didFailWithError error: Error) {
        completion?(["error": "Location error: \(error.localizedDescription)"])
        completion = nil
    }
    
    func locationManagerDidChangeAuthorization(_ manager: CLLocationManager) {
        let status = manager.authorizationStatus
        if status == .authorizedWhenInUse || status == .authorizedAlways {
            if completion != nil {
                manager.requestLocation()
            }
        } else if status != .notDetermined {
            completion?(["error": "Location permission denied"])
            completion = nil
        }
    }
}

// MARK: - Contacts Handler

class ContactsHandler {
    private let store = CNContactStore()
    
    func searchContacts(query: String, completion: @escaping ([String: Any]) -> Void) {
        store.requestAccess(for: .contacts) { granted, error in
            guard granted else {
                completion(["error": "Contacts permission denied"])
                return
            }
            
            let keysToFetch: [CNKeyDescriptor] = [
                CNContactGivenNameKey as CNKeyDescriptor,
                CNContactFamilyNameKey as CNKeyDescriptor,
                CNContactPhoneNumbersKey as CNKeyDescriptor,
                CNContactEmailAddressesKey as CNKeyDescriptor
            ]
            
            let predicate = CNContact.predicateForContacts(matchingName: query)
            
            do {
                let contacts = try self.store.unifiedContacts(matching: predicate, keysToFetch: keysToFetch)
                let results = contacts.prefix(10).map { contact -> [String: Any] in
                    [
                        "name": "\(contact.givenName) \(contact.familyName)".trimmingCharacters(in: .whitespaces),
                        "phones": contact.phoneNumbers.map { $0.value.stringValue },
                        "emails": contact.emailAddresses.map { $0.value as String }
                    ]
                }
                completion(["contacts": results, "count": results.count])
            } catch {
                completion(["error": "Contact search failed: \(error.localizedDescription)"])
            }
        }
    }
}

// MARK: - Camera Handler

class CameraHandler: NSObject, AVCapturePhotoCaptureDelegate, @unchecked Sendable {
    private var captureSession: AVCaptureSession?
    private var photoOutput: AVCapturePhotoOutput?
    private var completion: (([String: Any]) -> Void)?
    
    func capturePhoto(facing: String = "back", completion: @escaping ([String: Any]) -> Void) {
        self.completion = completion
        
        let status = AVCaptureDevice.authorizationStatus(for: .video)
        guard status == .authorized else {
            if status == .notDetermined {
                AVCaptureDevice.requestAccess(for: .video) { granted in
                    if granted {
                        self.doCapture(facing: facing)
                    } else {
                        completion(["error": "Camera permission denied"])
                    }
                }
                return
            }
            completion(["error": "Camera permission denied (status: \(status.rawValue))"])
            return
        }
        
        doCapture(facing: facing)
    }
    
    private func doCapture(facing: String) {
        let session = AVCaptureSession()
        session.sessionPreset = .photo
        
        let position: AVCaptureDevice.Position = facing == "front" ? .front : .back
        guard let device = AVCaptureDevice.default(.builtInWideAngleCamera, for: .video, position: position),
              let input = try? AVCaptureDeviceInput(device: device) else {
            completion?(["error": "Camera not available"])
            return
        }
        
        session.addInput(input)
        
        let output = AVCapturePhotoOutput()
        session.addOutput(output)
        self.photoOutput = output
        self.captureSession = session
        
        session.startRunning()
        
        // Small delay for camera to warm up
        DispatchQueue.main.asyncAfter(deadline: .now() + 0.5) {
            let settings = AVCapturePhotoSettings()
            output.capturePhoto(with: settings, delegate: self)
        }
    }
    
    func photoOutput(_ output: AVCapturePhotoOutput, didFinishProcessingPhoto photo: AVCapturePhoto, error: Error?) {
        captureSession?.stopRunning()
        captureSession = nil
        
        if let error {
            completion?(["error": "Photo capture failed: \(error.localizedDescription)"])
            completion = nil
            return
        }
        
        guard let imageData = photo.fileDataRepresentation() else {
            completion?(["error": "Failed to get photo data"])
            completion = nil
            return
        }
        
        // Save to temp file and return path + base64 thumbnail
        let tempURL = FileManager.default.temporaryDirectory.appendingPathComponent("openclaw_snap_\(Int(Date().timeIntervalSince1970)).jpg")
        do {
            // Compress to JPEG
            if let uiImage = UIImage(data: imageData),
               let jpegData = uiImage.jpegData(compressionQuality: 0.8) {
                try jpegData.write(to: tempURL)
                
                // Create small thumbnail for transmission
                let thumbSize = CGSize(width: 320, height: 240)
                let renderer = UIGraphicsImageRenderer(size: thumbSize)
                let thumb = renderer.jpegData(withCompressionQuality: 0.6) { ctx in
                    uiImage.draw(in: CGRect(origin: .zero, size: thumbSize))
                }
                
                completion?([
                    "ok": true,
                    "path": tempURL.path,
                    "size": jpegData.count,
                    "thumbnail": thumb.base64EncodedString(),
                    "width": Int(uiImage.size.width),
                    "height": Int(uiImage.size.height)
                ])
            } else {
                completion?(["error": "Failed to process image"])
            }
        } catch {
            completion?(["error": "Failed to save photo: \(error.localizedDescription)"])
        }
        completion = nil
    }
}

// MARK: - Device Info Handler

class DeviceHandler {
    func getInfo() -> [String: Any] {
        let device = UIDevice.current
        device.isBatteryMonitoringEnabled = true
        
        return [
            "name": device.name,
            "model": device.model,
            "systemName": device.systemName,
            "systemVersion": device.systemVersion,
            "batteryLevel": device.batteryLevel,
            "batteryState": batteryStateString(device.batteryState),
            "orientation": orientationString(device.orientation),
            "identifierForVendor": device.identifierForVendor?.uuidString ?? "unknown"
        ]
    }
    
    private func batteryStateString(_ state: UIDevice.BatteryState) -> String {
        switch state {
        case .unknown: return "unknown"
        case .unplugged: return "unplugged"
        case .charging: return "charging"
        case .full: return "full"
        @unknown default: return "unknown"
        }
    }
    
    private func orientationString(_ orientation: UIDeviceOrientation) -> String {
        switch orientation {
        case .portrait: return "portrait"
        case .portraitUpsideDown: return "portrait-upside-down"
        case .landscapeLeft: return "landscape-left"
        case .landscapeRight: return "landscape-right"
        case .faceUp: return "face-up"
        case .faceDown: return "face-down"
        default: return "unknown"
        }
    }
}
