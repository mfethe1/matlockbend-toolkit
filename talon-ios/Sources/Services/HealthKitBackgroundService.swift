import Foundation
import HealthKit

/// Uses HealthKit background delivery to get free app wake-ups every ~5 minutes.
/// When the app wakes, it reconnects to gateways and drains the command queue.
///
/// This is the most reliable iOS background execution path for health-aware users:
/// - Apple Watch wearers get automatic wake-ups on new health samples
/// - CGM (Dexcom, Libre) users get wake-ups every 5 min on new glucose readings
/// - Even basic step counting triggers wake-ups
///
/// The "trick": we register for health data delivery, and as a side effect,
/// we get to reconnect our WebSocket and drain queued commands.
@MainActor
final class HealthKitBackgroundService {
    
    private let healthStore = HKHealthStore()
    private var isAuthorized = false
    private var onWake: (() async -> Void)?
    
    /// Types we want to observe (triggers background delivery)
    private var observedTypes: [HKSampleType] {
        var types: [HKSampleType] = []
        
        // Heart rate — Apple Watch sends frequently
        if let hr = HKQuantityType.quantityType(forIdentifier: .heartRate) {
            types.append(hr)
        }
        // Step count — very common, updates throughout the day
        if let steps = HKQuantityType.quantityType(forIdentifier: .stepCount) {
            types.append(steps)
        }
        // Blood glucose — CGM users get readings every 5 min
        if let bg = HKQuantityType.quantityType(forIdentifier: .bloodGlucose) {
            types.append(bg)
        }
        // Active energy — frequent with Apple Watch
        if let energy = HKQuantityType.quantityType(forIdentifier: .activeEnergyBurned) {
            types.append(energy)
        }
        
        return types
    }
    
    func setup(onWake: @escaping () async -> Void) {
        self.onWake = onWake
        
        guard HKHealthStore.isHealthDataAvailable() else { return }
        
        let readTypes = Set(observedTypes)
        
        healthStore.requestAuthorization(toShare: nil, read: readTypes) { [weak self] success, _ in
            guard success else { return }
            Task { @MainActor in
                self?.isAuthorized = true
                self?.enableBackgroundDelivery()
            }
        }
    }
    
    private func enableBackgroundDelivery() {
        for type in observedTypes {
            healthStore.enableBackgroundDelivery(for: type, frequency: .immediate) { success, error in
                if let error {
                    print("HealthKit background delivery error for \(type): \(error)")
                }
            }
            
            // Set up observer query
            let query = HKObserverQuery(sampleType: type, predicate: nil) { [weak self] _, completionHandler, error in
                guard error == nil else {
                    completionHandler()
                    return
                }
                
                // This fires when new health data arrives — even in background!
                // Use this as our wake-up signal
                Task { @MainActor [weak self] in
                    await self?.onWake?()
                }
                
                completionHandler()
            }
            
            healthStore.execute(query)
        }
    }
    
    /// Get latest glucose readings (useful for diabetes management features)
    func getLatestGlucose(hours: Int = 4) async -> [[String: Any]] {
        guard let glucoseType = HKQuantityType.quantityType(forIdentifier: .bloodGlucose) else { return [] }
        
        let startDate = Calendar.current.date(byAdding: .hour, value: -hours, to: Date()) ?? Date()
        let predicate = HKQuery.predicateForSamples(withStart: startDate, end: Date(), options: .strictStartDate)
        let sortDescriptor = NSSortDescriptor(key: HKSampleSortIdentifierStartDate, ascending: false)
        
        return await withCheckedContinuation { continuation in
            let query = HKSampleQuery(sampleType: glucoseType, predicate: predicate, limit: 100, sortDescriptors: [sortDescriptor]) { _, samples, _ in
                let results = (samples as? [HKQuantitySample])?.map { sample -> [String: Any] in
                    [
                        "value": sample.quantity.doubleValue(for: HKUnit(from: "mg/dL")),
                        "unit": "mg/dL",
                        "timestamp": ISO8601DateFormatter().string(from: sample.startDate),
                        "source": sample.sourceRevision.source.name
                    ]
                } ?? []
                continuation.resume(returning: results)
            }
            healthStore.execute(query)
        }
    }
}
