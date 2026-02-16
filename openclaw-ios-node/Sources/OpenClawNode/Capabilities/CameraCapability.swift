#if os(iOS)
import AVFoundation
import UIKit

/// Camera capability — snap photos from front/back camera on demand.
public final class CameraCapability: NSObject, CapabilityHandler {
    public let name = "camera"
    public let actions = ["snap", "list"]
    
    private var captureSession: AVCaptureSession?
    private var photoOutput: AVCapturePhotoOutput?
    private var pendingCompletion: ((Result<[String: Any], Error>) -> Void)?
    private var currentFacing: AVCaptureDevice.Position = .back
    
    public func execute(action: String, params: [String: Any],
                       completion: @escaping (Result<[String: Any], Error>) -> Void) {
        switch action {
        case "list":
            let devices = AVCaptureDevice.DiscoverySession(
                deviceTypes: [.builtInWideAngleCamera],
                mediaType: .video,
                position: .unspecified
            ).devices.map { ["id": $0.uniqueID, "position": $0.position == .front ? "front" : "back"] }
            completion(.success(["cameras": devices]))
            
        case "snap":
            let facing = (params["facing"] as? String) == "front" ? AVCaptureDevice.Position.front : .back
            snapPhoto(facing: facing, completion: completion)
            
        default:
            completion(.failure(CapabilityError.unknownAction(action)))
        }
    }
    
    private func snapPhoto(facing: AVCaptureDevice.Position,
                          completion: @escaping (Result<[String: Any], Error>) -> Void) {
        let status = AVCaptureDevice.authorizationStatus(for: .video)
        guard status == .authorized else {
            if status == .notDetermined {
                AVCaptureDevice.requestAccess(for: .video) { [weak self] granted in
                    if granted {
                        self?.snapPhoto(facing: facing, completion: completion)
                    } else {
                        completion(.failure(CapabilityError.permissionDenied("camera")))
                    }
                }
                return
            }
            completion(.failure(CapabilityError.permissionDenied("camera")))
            return
        }
        
        pendingCompletion = completion
        currentFacing = facing
        
        let session = AVCaptureSession()
        session.sessionPreset = .photo
        
        guard let device = AVCaptureDevice.default(.builtInWideAngleCamera, for: .video, position: facing),
              let input = try? AVCaptureDeviceInput(device: device) else {
            completion(.failure(CapabilityError.notAvailable("camera")))
            return
        }
        
        session.addInput(input)
        
        let output = AVCapturePhotoOutput()
        session.addOutput(output)
        self.photoOutput = output
        self.captureSession = session
        
        session.startRunning()
        
        // Small delay to let camera warm up
        DispatchQueue.main.asyncAfter(deadline: .now() + 0.5) {
            let settings = AVCapturePhotoSettings()
            output.capturePhoto(with: settings, delegate: self)
        }
    }
}

extension CameraCapability: AVCapturePhotoCaptureDelegate {
    public func photoOutput(_ output: AVCapturePhotoOutput,
                           didFinishProcessingPhoto photo: AVCapturePhoto, error: Error?) {
        captureSession?.stopRunning()
        captureSession = nil
        
        if let error = error {
            pendingCompletion?(.failure(error))
            pendingCompletion = nil
            return
        }
        
        guard let data = photo.fileDataRepresentation() else {
            pendingCompletion?(.failure(CapabilityError.executionFailed("No image data")))
            pendingCompletion = nil
            return
        }
        
        let base64 = data.base64EncodedString()
        pendingCompletion?(.success([
            "image": base64,
            "format": "jpeg",
            "facing": currentFacing == .front ? "front" : "back",
            "width": photo.resolvedSettings.photoDimensions.width,
            "height": photo.resolvedSettings.photoDimensions.height
        ]))
        pendingCompletion = nil
    }
}
#endif
