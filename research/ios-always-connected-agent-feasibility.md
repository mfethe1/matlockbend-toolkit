# iOS Always-Connected AI Agent App — Technical Feasibility Report

**Date:** 2026-02-16  
**Scope:** Background execution, persistent connections, push-to-wake, HealthKit, camera, App Intents, Live Activities, creative workarounds

---

## Executive Summary

**iOS fundamentally opposes always-on background apps.** There is no single mechanism that gives you continuous background execution with full hardware access. The winning architecture is a **hybrid push-to-wake + layered background modes** approach, where APNS wakes the app on-demand, the app reconnects briefly, executes commands, and returns to sleep. Certain capabilities (camera, microphone) are **impossible from background** — period.

---

## 1. Background Execution Modes

### Comparison Matrix

| Mechanism | Execution Time | Frequency | Reliability | App Store Safe |
|-----------|---------------|-----------|-------------|----------------|
| **BGAppRefreshTask** | ~30 seconds | System-decided (hours) | Low — system optimizes | ✅ Yes |
| **BGProcessingTask** | Minutes | Overnight, on charger | Low — needs power+wifi | ✅ Yes |
| **Silent Push (APNS)** | ~30 seconds | On-demand from server | Medium — throttled | ✅ Yes |
| **VoIP Push (PushKit)** | Immediate wake | On-demand | High | ⚠️ **Must report CallKit call** |
| **Location background mode** | Continuous | Continuous | High | ⚠️ Must actually use location |
| **Audio background mode** | Continuous | Continuous | High | ⚠️ Must actually play audio |
| **HealthKit background delivery** | ~30 seconds per wake | Per new sample | Medium | ✅ Yes |
| **Bluetooth background mode** | Events-based | Per BLE event | High | ✅ If legitimately using BLE |

### What Real Apps Use

- **Life360 / Find My:** `location` background mode (significant location changes + continuous in some modes). This is their core feature so it's legitimate.
- **Fitness trackers (Strava, Nike Run):** `location` + sometimes `audio` (for voice coaching).
- **WhatsApp/Telegram/Signal:** **APNS push notifications exclusively.** They do NOT keep WebSockets alive in background. Messages arrive via APNS; the app reconnects when opened.

### Best Combo for Our Use Case

```
Primary: APNS silent push (on-demand wake, ~30s execution)
Secondary: Location background mode (if location tracking is a core feature)
Tertiary: HealthKit background delivery (for CGM/health data)
Bonus: BGAppRefreshTask (periodic state sync)
```

### ⚠️ VoIP Push — The Tempting Trap

Since iOS 13, **every VoIP push MUST report a call to CallKit**. As of iOS 26 SDK, apps that receive a VoIP push and fail to report a CallKit call are **terminated by the system**. This is NOT a viable workaround for non-calling apps. Apple will reject you.

---

## 2. Background WebSocket — The Hard Truth

### Can you keep a WebSocket alive in background?

**No.** This is definitively not supported:

- `URLSessionWebSocketTask` **explicitly does not support background URLSession configurations.** Apple's own forums confirm: "WebSocket tasks are not supported in background sessions."
- `NWConnection` (Network.framework) will be suspended when the app backgrounds.
- `shouldUseExtendedBackgroundIdleMode = true` on URLSessionConfiguration gives you a few extra minutes at best, not continuous.

### What messaging apps actually do

**They don't keep WebSockets alive.** The architecture is:

```
[Server] --APNS push--> [iOS] --wakes app--> [App reconnects WS] --fetches messages--> [Displays]
```

WhatsApp, Telegram, Signal all:
1. Maintain WebSocket **only while foregrounded**
2. Use APNS for all background message delivery  
3. Use Notification Service Extension for decryption/processing before display
4. Reconnect WebSocket when app returns to foreground

### Code Pattern: Resilient WebSocket with Background Awareness

```swift
class AgentWebSocketManager: NSObject {
    private var webSocket: URLSessionWebSocketTask?
    private var session: URLSession!
    
    func setup() {
        let config = URLSessionConfiguration.default
        config.shouldUseExtendedBackgroundIdleMode = true // Helps slightly
        config.waitsForConnectivity = true
        session = URLSession(configuration: config, delegate: self, delegateQueue: nil)
        
        NotificationCenter.default.addObserver(self,
            selector: #selector(appDidEnterBackground),
            name: UIApplication.didEnterBackgroundNotification, object: nil)
        NotificationCenter.default.addObserver(self,
            selector: #selector(appWillEnterForeground),
            name: UIApplication.willEnterForegroundNotification, object: nil)
    }
    
    func connect() {
        let url = URL(string: "wss://gateway.example.com/ws")!
        webSocket = session.webSocketTask(with: url)
        webSocket?.resume()
        listenForMessages()
    }
    
    @objc func appDidEnterBackground() {
        // WebSocket WILL be disconnected by iOS — accept it
        // Server should detect disconnect and queue commands for APNS delivery
    }
    
    @objc func appWillEnterForeground() {
        // Reconnect immediately
        connect()
    }
}
```

---

## 3. Push-to-Wake Pattern (Recommended Primary Architecture)

### Flow

```
Gateway detects command for device
  → Gateway sends APNS silent push (content-available: 1)
  → iOS wakes app in background (~30 seconds budget)
  → App connects to gateway via HTTP(S), fetches command
  → App executes command (location, contacts, health data)
  → App POSTs result back to gateway
  → App returns to sleep
```

### Latency Expectations

| Scenario | Latency |
|----------|---------|
| App in background, good network | **1-10 seconds** |
| App suspended, device awake | **2-15 seconds** |
| Device locked, on wifi | **5-30 seconds** |
| Low Power Mode / heavy throttling | **20 seconds to NEVER** |
| App force-quit by user | **May not wake at all** |

### Reliability Concerns

- **Silent pushes are "best effort"** — Apple explicitly throttles them
- They are NOT delivered if the app has been force-quit
- System budgets ~2-3 silent pushes per hour before throttling
- Low Power Mode dramatically reduces delivery
- **Not suitable for time-critical commands** (use visible push + tap as fallback)

### Code Pattern: APNS Wake Handler

```swift
// AppDelegate
func application(_ application: UIApplication,
                 didReceiveRemoteNotification userInfo: [AnyHashable: Any],
                 fetchCompletionHandler completionHandler: @escaping (UIBackgroundFetchResult) -> Void) {
    
    guard let commandId = userInfo["command_id"] as? String else {
        completionHandler(.noData)
        return
    }
    
    // You have ~30 seconds
    let task = UIApplication.shared.beginBackgroundTask {
        completionHandler(.failed)
    }
    
    Task {
        do {
            let command = try await GatewayAPI.fetchCommand(id: commandId)
            let result = try await CommandExecutor.execute(command)
            try await GatewayAPI.postResult(commandId: commandId, result: result)
            completionHandler(.newData)
        } catch {
            completionHandler(.failed)
        }
        UIApplication.shared.endBackgroundTask(task)
    }
}
```

### Hybrid: Visible Push + Inline Action

For higher reliability, send a **visible notification** with action buttons:

```swift
// Notification Service Extension — process before display
class NotificationService: UNNotificationServiceExtension {
    override func didReceive(_ request: UNNotificationRequest,
                            withContentHandler contentHandler: @escaping (UNNotificationContent) -> Void) {
        let content = request.content.mutableCopy() as! UNMutableNotificationContent
        
        // Pre-fetch command details, attach to notification
        if let commandId = request.content.userInfo["command_id"] as? String {
            content.title = "Agent Request"
            content.body = "Tap to execute: Get current location"
            content.categoryIdentifier = "AGENT_COMMAND"
        }
        contentHandler(content)
    }
}
```

---

## 4. HealthKit Background Delivery

### How It Works

HealthKit has a **first-class background delivery mechanism**:

```swift
func setupHealthKitBackgroundDelivery() {
    let healthStore = HKHealthStore()
    
    // Request authorization for glucose
    let glucoseType = HKQuantityType(.bloodGlucose)
    
    healthStore.requestAuthorization(toShare: nil, read: [glucoseType]) { success, error in
        guard success else { return }
        
        // Enable background delivery — wakes app when new samples arrive
        healthStore.enableBackgroundDelivery(for: glucoseType,
                                             frequency: .immediate) { success, error in
            if success {
                print("Background delivery enabled for glucose")
            }
        }
        
        // Set up observer query
        let query = HKObserverQuery(sampleType: glucoseType, predicate: nil) {
            query, completionHandler, error in
            
            // App is woken here — fetch latest samples
            let sortDescriptor = NSSortDescriptor(key: HKSampleSortIdentifierStartDate,
                                                   ascending: false)
            let sampleQuery = HKSampleQuery(sampleType: glucoseType,
                                            predicate: nil,
                                            limit: 10,
                                            sortDescriptors: [sortDescriptor]) { _, samples, _ in
                if let samples = samples as? [HKQuantitySample] {
                    // Forward to gateway
                    Task {
                        try? await GatewayAPI.postHealthData(samples: samples)
                    }
                }
                completionHandler() // MUST call this
            }
            healthStore.execute(sampleQuery)
        }
        healthStore.execute(query)
    }
}
```

### Frequency Options

- `.immediate` — wakes app as soon as new data is saved (best for CGM)
- `.hourly` — batched hourly
- `.daily` — once per day

### How CGM Apps Do It

- **Dexcom G6/G7:** The Dexcom app itself receives data via Bluetooth from the sensor/transmitter. It writes to HealthKit. Third-party apps then use `enableBackgroundDelivery` + `HKObserverQuery` to get notified.
- **Sugarmate:** Uses HealthKit observer queries with `.immediate` frequency to pick up new glucose readings. Also pulls from Dexcom Share API server-side.
- **Nightscout:** Typically runs a server component. The iOS app polls the Nightscout server or uses HealthKit background delivery.

### Limitations

- Background delivery wakes your app for **~30 seconds** per event
- With `.immediate` frequency and a CGM writing every 5 minutes, you get woken ~288 times/day — this is **legitimate and Apple allows it** for health apps
- **This is actually a great secondary wake mechanism** — if the user has a CGM, your app gets woken every 5 minutes for free

---

## 5. Camera/Microphone from Background

### Short Answer: **Impossible.**

Apple explicitly prohibits camera access from background:

> "Camera usage is prohibited while in the background. If you attempt to start running a camera while in the background, the capture session sends an `AVCaptureSessionWasInterruptedNotification` with `AVCaptureSessionInterruptionReasonVideoDeviceNotAvailableInBackground`."

### No Workarounds Exist

- ❌ Shortcuts/Intents cannot trigger camera capture without bringing app to foreground
- ❌ No background mode enables camera access
- ❌ Even VoIP apps cannot use camera in background (only audio)
- ❌ Notification Service Extensions have no camera access

### What You CAN Do

1. **Send a visible push notification** → user taps → app opens → camera captures
2. **Use App Intents/Siri** → "Hey Siri, take a photo with [AppName]" → app opens to foreground → captures
3. **Live Activity with tap action** → user taps Dynamic Island → app opens → captures

**Microphone** has similar restrictions but audio background mode allows **recording** if your app is an audio app (think voice memos). This requires the `audio` background mode and must be the app's primary purpose.

---

## 6. App Intents / Siri (iOS 17-18+)

### Current State (iOS 18.4+)

The App Intents framework has evolved significantly:

```swift
import AppIntents

struct GetLocationIntent: AppIntent {
    static var title: LocalizedStringResource = "Get My Location"
    static var description = IntentDescription("Returns current device location")
    
    // Siri can trigger this directly
    static var parameterSummary: some ParameterSummary {
        Summary("Get current location")
    }
    
    func perform() async throws -> some IntentResult & ReturnsValue<String> & ProvidesDialog {
        let location = try await LocationManager.shared.getCurrentLocation()
        let result = "Lat: \(location.latitude), Lon: \(location.longitude)"
        return .result(value: result, dialog: "Your location is \(result)")
    }
}

struct TakePhotoIntent: AppIntent {
    static var title: LocalizedStringResource = "Take a Photo"
    
    // This WILL open the app to foreground
    static var openAppWhenRun: Bool = true
    
    func perform() async throws -> some IntentResult & ReturnsValue<IntentFile> {
        let image = try await CameraManager.shared.capturePhoto()
        let data = image.jpegData(compressionQuality: 0.8)!
        return .result(value: IntentFile(data: data, filename: "capture.jpg"))
    }
}
```

### Key Capabilities (iOS 18+)

- **Assistant Schemas:** Conform your intents to Apple's assistant schemas for deep Siri integration
- **Rich results:** Return images, files, dialogs, snippets
- **Multi-step flows:** Siri can chain intents, ask follow-up questions via `needsValueDialog`
- **Shortcuts integration:** All App Intents are automatically available in Shortcuts
- **Spotlight integration:** Intents appear as Spotlight suggestions
- **Apple Intelligence (iOS 18.4+):** Siri can reason about your app's intents and chain them with other apps

### Relevance for Our App

App Intents are **the best way to handle user-initiated commands**:
- "Hey Siri, ask Agent to get my location" → runs without opening app
- "Hey Siri, ask Agent to take a photo" → opens app, captures, returns
- "Hey Siri, ask Agent to check my glucose" → reads HealthKit, returns value
- Users can build complex Shortcuts combining your intents

---

## 7. Live Activities / Dynamic Island

### Perfect for Agent Status

```swift
import ActivityKit

// Define the activity attributes
struct AgentActivityAttributes: ActivityAttributes {
    public struct ContentState: Codable, Hashable {
        var status: String          // "Connected", "Processing", "Waiting"
        var lastCommand: String     // "Location requested"
        var pendingCount: Int       // Number of pending requests
        var emoji: String           // Status emoji
    }
    var agentName: String
}

// Start a Live Activity
func startAgentActivity() throws -> Activity<AgentActivityAttributes> {
    let attributes = AgentActivityAttributes(agentName: "OpenClaw Agent")
    let state = AgentActivityAttributes.ContentState(
        status: "Connected",
        lastCommand: "Idle",
        pendingCount: 0,
        emoji: "🟢"
    )
    
    let content = ActivityContent(state: state, staleDate: nil)
    return try Activity.request(
        attributes: attributes,
        content: content,
        pushType: .token  // Can update via APNS!
    )
}

// Update via push token
func getActivityPushToken(activity: Activity<AgentActivityAttributes>) async {
    for await token in activity.pushTokenUpdates {
        let tokenString = token.map { String(format: "%02x", $0) }.joined()
        // Send this token to your gateway — it can now update the Live Activity directly
        try? await GatewayAPI.registerActivityToken(tokenString)
    }
}
```

### Live Activity Capabilities

- **Lock Screen widget:** Shows agent status without unlocking
- **Dynamic Island (iPhone 14 Pro+):** Compact/expanded views
- **Always-On Display:** Visible even on dimmed screen
- **Push updates:** Gateway can update the Live Activity via APNS (separate from app wakes!)
- **Duration:** Up to 8 hours active, then 4 hours in "ended" state on Lock Screen
- **Tap to open:** User taps → opens app at relevant screen

### Use Cases for Our App

| Display | Use |
|---------|-----|
| Dynamic Island compact | 🟢 Connected / 🔴 Disconnected |
| Dynamic Island expanded | Last command + pending count |
| Lock Screen | Full status: connection, last activity, health data summary |
| Tap action | Opens app to command queue |

### Push-Updated Live Activity (Key Pattern!)

The gateway can update the Live Activity appearance **without waking the app**:

```json
{
  "aps": {
    "timestamp": 1708000000,
    "event": "update",
    "content-state": {
      "status": "Processing",
      "lastCommand": "Getting location...",
      "pendingCount": 1,
      "emoji": "⏳"
    }
  }
}
```

---

## 8. Creative Workarounds & Architecture Recommendations

### The "Location Anchor" Pattern

If location tracking is a legitimate feature (and for an AI agent, "where am I" is legitimate):

```swift
// Request "Always" location permission
// Use significant location changes — low power, wakes app on ~500m moves
let locationManager = CLLocationManager()
locationManager.requestAlwaysAuthorization()
locationManager.startMonitoringSignificantLocationChanges()
// App gets woken on each significant change — you can do work for ~10 seconds
```

This keeps the app in iOS's "important" list and improves silent push delivery reliability.

### The "HealthKit Heartbeat" Pattern

If health monitoring is a feature, HealthKit background delivery gives you regular wake-ups:

```swift
// Register for multiple health types = more wake-up opportunities
let types: [HKSampleType] = [
    .quantityType(forIdentifier: .heartRate)!,
    .quantityType(forIdentifier: .stepCount)!,
    .quantityType(forIdentifier: .bloodGlucose)!,
    .quantityType(forIdentifier: .oxygenSaturation)!,
]

for type in types {
    healthStore.enableBackgroundDelivery(for: type, frequency: .immediate) { _, _ in }
}
// Each health sample from Apple Watch/CGM wakes your app
// During that wake, you can also check for pending gateway commands
```

### The "Notification Service Extension" Pattern

For command execution that doesn't need device hardware:

```swift
// Notification Service Extension — runs even if app is killed!
// Gets ~30 seconds of execution time
class CommandNotificationService: UNNotificationServiceExtension {
    override func didReceive(_ request: UNNotificationRequest,
                            withContentHandler contentHandler: @escaping (UNNotificationContent) -> Void) {
        
        let content = request.content.mutableCopy() as! UNMutableNotificationContent
        
        // Execute lightweight commands here
        if let command = request.content.userInfo["command"] as? String {
            switch command {
            case "ping":
                // Respond to gateway
                Task {
                    try? await GatewayAPI.pong()
                }
                content.title = "Agent Active"
                content.body = "Ping acknowledged"
            default:
                break
            }
        }
        contentHandler(content)
    }
}
```

### BGContinuedProcessingTask (iOS 26 / WWDC 2025 — NEW!)

Apple announced `BGContinuedProcessingTask` at WWDC 2025:
- Allows **continued background processing** when user leaves app
- More generous time budgets than BGProcessingTask
- Still system-managed but much better for our use case
- **Target iOS 26+ for this capability**

### Recommended Architecture

```
┌─────────────────────────────────────────────────┐
│                  GATEWAY (Backend)                │
│                                                   │
│  Command Queue ──→ APNS Silent Push ──→ iOS App  │
│  Command Queue ──→ APNS Visible Push (fallback)  │
│  Status Updates ──→ APNS Live Activity Update    │
│  WebSocket ←──→ iOS App (foreground only)        │
└─────────────────────────────────────────────────┘

┌─────────────────────────────────────────────────┐
│                  iOS APP                          │
│                                                   │
│  FOREGROUND:                                      │
│    WebSocket ←→ Gateway (real-time)               │
│    Full hardware access (camera, mic, etc.)       │
│                                                   │
│  BACKGROUND (layered wake sources):               │
│    1. APNS silent push → fetch & execute command  │
│    2. Location significant changes → check queue  │
│    3. HealthKit observer → check queue + sync     │
│    4. BGAppRefreshTask → periodic state sync      │
│                                                   │
│  ALWAYS VISIBLE:                                  │
│    Live Activity → agent status on Lock Screen    │
│    Dynamic Island → connection indicator          │
│                                                   │
│  USER-INITIATED:                                  │
│    App Intents/Siri → "Ask agent to..."           │
│    Notification tap → open to command             │
│    Shortcut automation → scheduled commands       │
└─────────────────────────────────────────────────┘
```

### Command Capability Matrix

| Command | Background? | Mechanism | Latency |
|---------|-------------|-----------|---------|
| **Get location** | ✅ Yes | Silent push + CLLocation | 2-30s |
| **Get contacts** | ✅ Yes | Silent push + Contacts framework | 2-30s |
| **Get health data** | ✅ Yes | Silent push or HK observer | 2-30s |
| **Take photo** | ❌ No | Visible push → user tap → foreground | User-dependent |
| **Record audio** | ❌ No* | Visible push → user tap → foreground | User-dependent |
| **Run Shortcut** | ⚠️ Partial | App Intent (some run without foreground) | 1-5s |
| **Send data** | ✅ Yes | Any wake mechanism + HTTP POST | 2-30s |

*Audio recording possible with audio background mode if the app is a legitimate audio app.

---

## Key Takeaways

1. **Don't fight iOS — work with it.** The push-to-wake pattern is how every major app works.
2. **Layer your background modes.** Location + HealthKit + silent push + BGAppRefreshTask = maximum wake opportunities.
3. **Live Activities are a game-changer** for agent UX — persistent status without opening the app.
4. **Camera/mic require foreground.** No workaround exists. Design UX around user taps.
5. **App Intents are your Siri integration** — powerful, well-supported, Apple-endorsed.
6. **VoIP push is a dead end** — Apple has locked it down to CallKit-only.
7. **Target iOS 26+ for BGContinuedProcessingTask** — the best new background API.
8. **Notification Service Extensions** run even when the app is killed — use for lightweight commands.
9. **Expect 2-30 second latency** for background commands, with occasional failures. Design for async.
10. **HealthKit background delivery with CGM = free ~5-minute wake cycles** — incredible for health-focused agent apps.
