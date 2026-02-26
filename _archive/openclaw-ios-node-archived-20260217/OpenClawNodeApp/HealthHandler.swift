import Foundation
import HealthKit

class HealthHandler {
    private let store = HKHealthStore()
    private var authorized = false
    
    // Types we want to read
    private let readTypes: Set<HKObjectType> = {
        var types = Set<HKObjectType>()
        // Blood glucose (CGM)
        if let bg = HKObjectType.quantityType(forIdentifier: .bloodGlucose) { types.insert(bg) }
        // Insulin delivery
        if let insulin = HKObjectType.quantityType(forIdentifier: .insulinDelivery) { types.insert(insulin) }
        // Carbohydrates
        if let carbs = HKObjectType.quantityType(forIdentifier: .dietaryCarbohydrates) { types.insert(carbs) }
        // Heart rate
        if let hr = HKObjectType.quantityType(forIdentifier: .heartRate) { types.insert(hr) }
        // Steps
        if let steps = HKObjectType.quantityType(forIdentifier: .stepCount) { types.insert(steps) }
        // Active energy
        if let energy = HKObjectType.quantityType(forIdentifier: .activeEnergyBurned) { types.insert(energy) }
        return types
    }()
    
    var isAvailable: Bool {
        HKHealthStore.isHealthDataAvailable()
    }
    
    func requestAuthorization(completion: @escaping (Bool) -> Void) {
        guard isAvailable else {
            completion(false)
            return
        }
        
        store.requestAuthorization(toShare: nil, read: readTypes) { [weak self] success, error in
            self?.authorized = success
            completion(success)
        }
    }
    
    // MARK: - Blood Glucose (CGM)
    
    func getBloodGlucose(hours: Int = 4, completion: @escaping ([String: Any]) -> Void) {
        guard isAvailable else {
            completion(["error": "HealthKit not available on this device"])
            return
        }
        
        guard let bgType = HKQuantityType.quantityType(forIdentifier: .bloodGlucose) else {
            completion(["error": "Blood glucose type not available"])
            return
        }
        
        let now = Date()
        let startDate = Calendar.current.date(byAdding: .hour, value: -hours, to: now)!
        let predicate = HKQuery.predicateForSamples(withStart: startDate, end: now, options: .strictStartDate)
        let sortDescriptor = NSSortDescriptor(key: HKSampleSortIdentifierStartDate, ascending: false)
        
        let query = HKSampleQuery(sampleType: bgType, predicate: predicate, limit: 100, sortDescriptors: [sortDescriptor]) { _, samples, error in
            if let error {
                completion(["error": "BG query failed: \(error.localizedDescription)"])
                return
            }
            
            guard let samples = samples as? [HKQuantitySample], !samples.isEmpty else {
                completion(["readings": [] as [Any], "message": "No blood glucose data in last \(hours) hours"])
                return
            }
            
            let mgdlUnit = HKUnit(from: "mg/dL")
            let readings = samples.map { sample -> [String: Any] in
                [
                    "value": sample.quantity.doubleValue(for: mgdlUnit),
                    "unit": "mg/dL",
                    "timestamp": ISO8601DateFormatter().string(from: sample.startDate),
                    "source": sample.sourceRevision.source.name
                ]
            }
            
            let latest = samples.first!
            let latestValue = latest.quantity.doubleValue(for: mgdlUnit)
            
            // Calculate trend (rising/falling/stable)
            var trend = "stable"
            if samples.count >= 2 {
                let prev = samples[1].quantity.doubleValue(for: mgdlUnit)
                let diff = latestValue - prev
                if diff > 10 { trend = "rising" }
                else if diff > 20 { trend = "rising_fast" }
                else if diff < -10 { trend = "falling" }
                else if diff < -20 { trend = "falling_fast" }
            }
            
            completion([
                "current": latestValue,
                "unit": "mg/dL",
                "trend": trend,
                "timestamp": ISO8601DateFormatter().string(from: latest.startDate),
                "source": latest.sourceRevision.source.name,
                "readings": readings,
                "count": readings.count,
                "hours": hours
            ])
        }
        
        store.execute(query)
    }
    
    // MARK: - Insulin Delivery
    
    func getInsulinDelivery(hours: Int = 4, completion: @escaping ([String: Any]) -> Void) {
        guard let insulinType = HKQuantityType.quantityType(forIdentifier: .insulinDelivery) else {
            completion(["error": "Insulin delivery type not available"])
            return
        }
        
        let now = Date()
        let startDate = Calendar.current.date(byAdding: .hour, value: -hours, to: now)!
        let predicate = HKQuery.predicateForSamples(withStart: startDate, end: now, options: .strictStartDate)
        let sortDescriptor = NSSortDescriptor(key: HKSampleSortIdentifierStartDate, ascending: false)
        
        let query = HKSampleQuery(sampleType: insulinType, predicate: predicate, limit: 50, sortDescriptors: [sortDescriptor]) { _, samples, error in
            if let error {
                completion(["error": "Insulin query failed: \(error.localizedDescription)"])
                return
            }
            
            guard let samples = samples as? [HKQuantitySample] else {
                completion(["deliveries": [] as [Any], "total_units": 0])
                return
            }
            
            let iuUnit = HKUnit.internationalUnit()
            var totalUnits = 0.0
            let deliveries = samples.map { sample -> [String: Any] in
                let units = sample.quantity.doubleValue(for: iuUnit)
                totalUnits += units
                
                // Check metadata for basal vs bolus
                let reason = sample.metadata?[HKMetadataKeyInsulinDeliveryReason] as? Int
                let deliveryType = reason == 1 ? "basal" : reason == 2 ? "bolus" : "unknown"
                
                return [
                    "units": units,
                    "type": deliveryType,
                    "timestamp": ISO8601DateFormatter().string(from: sample.startDate),
                    "source": sample.sourceRevision.source.name
                ]
            }
            
            completion([
                "deliveries": deliveries,
                "total_units": totalUnits,
                "count": deliveries.count,
                "hours": hours
            ])
        }
        
        store.execute(query)
    }
    
    // MARK: - Heart Rate
    
    func getHeartRate(minutes: Int = 30, completion: @escaping ([String: Any]) -> Void) {
        guard let hrType = HKQuantityType.quantityType(forIdentifier: .heartRate) else {
            completion(["error": "Heart rate type not available"])
            return
        }
        
        let now = Date()
        let startDate = Calendar.current.date(byAdding: .minute, value: -minutes, to: now)!
        let predicate = HKQuery.predicateForSamples(withStart: startDate, end: now, options: .strictStartDate)
        let sortDescriptor = NSSortDescriptor(key: HKSampleSortIdentifierStartDate, ascending: false)
        
        let query = HKSampleQuery(sampleType: hrType, predicate: predicate, limit: 30, sortDescriptors: [sortDescriptor]) { _, samples, error in
            if let error {
                completion(["error": "HR query failed: \(error.localizedDescription)"])
                return
            }
            
            guard let samples = samples as? [HKQuantitySample], !samples.isEmpty else {
                completion(["readings": [] as [Any], "message": "No heart rate data"])
                return
            }
            
            let bpmUnit = HKUnit.count().unitDivided(by: .minute())
            let readings = samples.map { sample -> [String: Any] in
                [
                    "bpm": Int(sample.quantity.doubleValue(for: bpmUnit)),
                    "timestamp": ISO8601DateFormatter().string(from: sample.startDate)
                ]
            }
            
            let latestBPM = Int(samples.first!.quantity.doubleValue(for: bpmUnit))
            
            completion([
                "current_bpm": latestBPM,
                "readings": readings,
                "count": readings.count,
                "minutes": minutes
            ])
        }
        
        store.execute(query)
    }
    
    // MARK: - Summary
    
    func getHealthSummary(completion: @escaping ([String: Any]) -> Void) {
        var summary: [String: Any] = ["timestamp": ISO8601DateFormatter().string(from: Date())]
        let group = DispatchGroup()
        
        group.enter()
        getBloodGlucose(hours: 2) { result in
            summary["blood_glucose"] = result
            group.leave()
        }
        
        group.enter()
        getInsulinDelivery(hours: 4) { result in
            summary["insulin"] = result
            group.leave()
        }
        
        group.enter()
        getHeartRate(minutes: 15) { result in
            summary["heart_rate"] = result
            group.leave()
        }
        
        group.notify(queue: .main) {
            completion(summary)
        }
    }
}
