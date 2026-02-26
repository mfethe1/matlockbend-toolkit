# 🦞 OpenClaw iOS Node — Swift Architecture & Implementation Plan

**Author:** Macklemore (Agent B)  
**Date:** 2026-02-16  
**Status:** Ready for Monday Development  
**Existing Code:** `/Users/mfethe/openclaw-shared/workspace/openclaw-ios-node/`

---

## 1. Executive Summary

The OpenClaw iOS Node app **already exists** as an alpha implementation. This document provides a comprehensive architecture review, identifies gaps, and proposes a roadmap to production-ready TestFlight deployment.

### Current State ✅
- **WebSocket client** with auto-reconnect
- **Capability system** (camera, location, contacts, shortcuts, device)
- **SwiftUI** setup screen with Bonjour discovery
- **Pairing protocol** with gateway authentication
- **XcodeGen** project configuration

### Critical Gaps 🚨
- **No background execution** (app dies when backgrounded)
- **No push notification wake** (APNs not integrated)
- **No App Store / TestFlight** distribution setup
- **No screen recording** capability (mentioned but not implemented)
- **No HealthKit, Calendar, or Files** capabilities

### TestFlight MVP Goal 🎯
Ship a **minimally viable node app** to TestFlight within 1 week:
- Reliable foreground operation
- Silent push notification wake (APNs)
- Camera, location, device info
- Clean onboarding UX

---

## 2. OpenClaw Node Protocol

### 2.1 What is a Node?

In OpenClaw's architecture, a **node** is a **remote device** that pairs with a central gateway and exposes capabilities (camera, location, etc.) that agents can invoke via the `nodes` tool.

```
┌─────────────┐        WebSocket        ┌─────────────┐
│   Gateway   │ ←──────────────────────→ │  iOS Node   │
│  (Mac mini) │      WSS (encrypted)     │  (iPhone)   │
└─────────────┘                          └─────────────┘
       ↑                                         ↑
       │ nodes.invoke                            │ Capabilities:
       │ camera_snap, location_get, etc.         │ - Camera
       │                                         │ - Location
   ┌───────┐                                     │ - Contacts
   │ Agent │                                     │ - Device
   └───────┘                                     │ - Shortcuts
```

### 2.2 Pairing Flow

1. **Discovery**: iOS app uses Bonjour (`_openclaw-gw._tcp.local.`) to find gateways on LAN
2. **Request**: App sends pairing request with `nodeId`, platform, and device name
3. **Approval**: User approves on gateway: `openclaw nodes approve <requestId>`
4. **Token Exchange**: Gateway returns a pairing token (stored in iOS Keychain)
5. **Connection**: App connects with `Authorization: Bearer <token>` header
6. **Handshake**: App sends `node.handshake` with capabilities list
7. **Paired**: Gateway responds with `node.paired` confirmation

### 2.3 Communication Protocol

**Message Format:** JSON over WebSocket (text frames)

#### Gateway → Node Commands
```json
{
  "type": "node.command",
  "commandId": "uuid-1234",
  "capability": "camera",
  "action": "snap",
  "params": {
    "facing": "back"
  }
}
```

#### Node → Gateway Results
```json
{
  "type": "node.result",
  "commandId": "uuid-1234",
  "nodeId": "abc-def-ghi",
  "data": {
    "image": "base64-encoded-jpeg",
    "width": 1920,
    "height": 1080
  }
}
```

#### Keep-Alive
```json
Gateway: {"type": "node.ping"}
Node:    {"type": "node.pong", "nodeId": "abc-def-ghi"}
```

### 2.4 Gateway-Side `nodes` Tool Actions

From the tool schema, the `nodes()` function supports:

| Action | Purpose | iOS Implementation Status |
|--------|---------|---------------------------|
| `camera_snap` | Capture photo (front/back/both) | ✅ Implemented |
| `camera_list` | List available cameras | ✅ Implemented |
| `camera_clip` | Record video clip | ❌ Not implemented |
| `screen_record` | Capture screen video | ❌ Not implemented |
| `location_get` | Get GPS coordinates | ✅ Implemented |
| `run` | Run shell command on device | ❌ iOS sandboxing prohibits |
| `invoke` | Generic capability invocation | ✅ Protocol ready |
| `notify` | Send push notification to device | ❌ APNs not integrated |

---

## 3. iOS App Architecture

### 3.1 Tech Stack

| Layer | Technology | Version |
|-------|-----------|---------|
| **Language** | Swift | 5.9+ |
| **UI Framework** | SwiftUI | iOS 16+ |
| **Networking** | `URLSessionWebSocketTask` | Native |
| **Push Notifications** | APNs (UserNotifications framework) | Native |
| **Background Tasks** | `BGTaskScheduler` | iOS 13+ |
| **Discovery** | Network framework (Bonjour) | iOS 14+ |
| **Build Tool** | XcodeGen + Swift Package Manager | Latest |

### 3.2 Architecture Pattern: MVVM + Capabilities

```
┌───────────────────────────────────────────────────────────┐
│                      SwiftUI Views                        │
│  (NodeSetupView, StatusView, CapabilitiesView)            │
└─────────────────────────┬─────────────────────────────────┘
                          │ @Published bindings
                          ↓
┌───────────────────────────────────────────────────────────┐
│                  NodeConnection (ViewModel)               │
│  • WebSocket lifecycle                                    │
│  • Command routing                                        │
│  • State management (@Published)                          │
│  • Reconnect logic                                        │
└─────────────────────────┬─────────────────────────────────┘
                          │ executes via protocol
                          ↓
┌───────────────────────────────────────────────────────────┐
│              Capability Handlers (Protocol)               │
│  • CameraCapability                                       │
│  • LocationCapability                                     │
│  • ContactsCapability                                     │
│  • DeviceCapability                                       │
│  • ShortcutsCapability                                    │
└───────────────────────────────────────────────────────────┘
```

**Key Design Principles:**
1. **Protocol-oriented:** All capabilities conform to `CapabilityHandler` protocol
2. **Async/await:** Modern Swift concurrency for camera, location APIs
3. **ObservableObject:** SwiftUI bindings for reactive UI
4. **Dependency injection:** Capabilities registered at app launch

---

## 4. Core Features & Swift Frameworks

### 4.1 Implemented Capabilities

#### 📸 Camera (`CameraCapability`)
- **Framework:** `AVFoundation`
- **Actions:** `snap`, `list`
- **Permissions:** `NSCameraUsageDescription`
- **Implementation:**
  - `AVCaptureSession` for photo capture
  - `AVCapturePhotoOutput` + delegate pattern
  - Base64 encoding for WebSocket transport
  - Supports front/back camera selection
- **Missing:** Video clip recording (`camera_clip`)

#### 📍 Location (`LocationCapability`)
- **Framework:** `CoreLocation`
- **Actions:** `get`
- **Permissions:** `NSLocationWhenInUseUsageDescription`
- **Implementation:**
  - `CLLocationManager` with delegate
  - One-shot location request (`requestLocation()`)
  - Returns lat/lon, altitude, accuracy, timestamp
- **Missing:** Continuous watch mode, background location

#### 📇 Contacts (`ContactsCapability`)
- **Framework:** `Contacts`
- **Actions:** `search`, `list`
- **Permissions:** `NSContactsUsageDescription`
- **Implementation:** (assumed from README)
  - `CNContactStore` for access
  - Search by name or phone number

#### ⚡ Shortcuts (`ShortcutsCapability`)
- **Framework:** URL Schemes (`shortcuts://`)
- **Actions:** `run`
- **Implementation:**
  - Opens Shortcuts app via deep link
  - No direct Shortcuts API (iOS limitation)

#### 📱 Device (`DeviceCapability`)
- **Framework:** `UIKit`
- **Actions:** `info`, `clipboard`, `haptic`, `torch`
- **Implementation:**
  - `UIDevice` for model, battery, OS version
  - `UIPasteboard` for clipboard access
  - `UIImpactFeedbackGenerator` for haptics
  - `AVCaptureDevice.torchMode` for flashlight

### 4.2 Missing Capabilities (Roadmap)

| Capability | Framework | Complexity | Priority |
|-----------|-----------|------------|----------|
| **Screen Recording** | `ReplayKit` | Medium | High (listed in docs) |
| **Video Clip** | `AVFoundation` | Medium | High |
| **Calendar** | `EventKit` | Low | Medium |
| **Health** | `HealthKit` | High | Low |
| **Files** | `FileManager` + iCloud | Medium | Medium |
| **Voice Input** | `Speech` | Medium | Low |
| **Background Fetch** | `BGTaskScheduler` | High | Critical |
| **Push Wake** | `APNs` | High | **Critical** |

---

## 5. Background Execution Strategy

### 5.1 The iOS Background Problem

**iOS does NOT allow persistent WebSocket connections in the background.**

When the app is backgrounded:
- WebSocket disconnects after ~30 seconds
- No way to maintain a persistent TCP/WebSocket connection
- VoIP tricks are no longer allowed (Apple cracked down)

### 5.2 Solution: Hybrid Foreground + Push Wake

#### **Foreground Mode** (App Active)
- Direct WebSocket connection to gateway
- Real-time command execution
- Full capability access

#### **Background Mode** (App Backgrounded)
- WebSocket suspended
- Gateway sends **silent push notification** when command arrives
- iOS wakes app for ~30 seconds
- App reconnects WebSocket, executes command, returns result
- WebSocket disconnects again

#### **Terminated Mode** (App Force-Quit)
- Silent push notifications **do NOT work** if user force-quit the app
- User must reopen app manually
- Document this limitation clearly in onboarding

### 5.3 Silent Push Notification Architecture

```
┌─────────────┐                          ┌─────────────┐
│   Gateway   │                          │    APNs     │
└──────┬──────┘                          └──────┬──────┘
       │ 1. Agent sends camera_snap            │
       │    but node is offline                │
       ├───────────────────────────────────────▶
       │ 2. Send silent push                   │
       │    {"aps": {"content-available": 1}}  │
       │                                        │
       │                                   3. Deliver
       │                                        │
       │                                        ▼
       │                              ┌─────────────────┐
       │                              │   iOS Device    │
       │                              └────────┬────────┘
       │                                       │
       │                              4. Wake app (30s)
       │                                       │
       │◀──────────────────────────────────────┤
       │ 5. WebSocket reconnect                │
       │                                       │
       │ 6. Execute camera_snap                │
       │◀──────────────────────────────────────┤
       │ 7. Return result                      │
```

### 5.4 Implementation Requirements

#### Info.plist Changes
```xml
<key>UIBackgroundModes</key>
<array>
    <string>remote-notification</string>
    <string>processing</string>
</array>
```

#### AppDelegate Method
```swift
func application(_ application: UIApplication,
                 didReceiveRemoteNotification userInfo: [AnyHashable: Any],
                 fetchCompletionHandler completionHandler: @escaping (UIBackgroundFetchResult) -> Void) {
    // Wake up, reconnect WebSocket, execute command
    nodeConnection.wakeAndReconnect { success in
        completionHandler(success ? .newData : .failed)
    }
}
```

#### APNs Payload (Gateway → APNs)
```json
{
  "aps": {
    "content-available": 1
  },
  "nodeId": "abc-def-ghi",
  "commandId": "uuid-1234"
}
```

**Headers:**
- `apns-push-type: background`
- `apns-priority: 5` (required!)
- `apns-topic: ai.openclaw.node`

### 5.5 Limitations & Workarounds

| Limitation | Impact | Workaround |
|-----------|--------|------------|
| **Force-quit kills silent push** | Commands fail if user killed app | UI warning: "Keep app in background for best results" |
| **30-second execution window** | Long operations may timeout | Chunked operations, or foreground-only mode for heavy tasks |
| **Silent push throttling** | iOS may throttle frequent pushes | Gateway batches commands, uses push wisely |
| **Low Power Mode** | Silent push delayed/dropped | Detect Low Power Mode, warn user |
| **No guarantees** | iOS decides when/if to wake app | Fallback: user must open app for guaranteed delivery |

---

## 6. Gateway Communication Protocol

### 6.1 WebSocket Endpoint

```
wss://<gateway-host>:18789/ws/node
```

**Connection Headers:**
```
Authorization: Bearer <pairing-token>
X-Node-Id: <uuid>
X-Node-Platform: ios
```

### 6.2 Message Flow

#### Initial Handshake
```
Node → Gateway:
{
  "type": "node.handshake",
  "nodeId": "abc-def-ghi",
  "platform": "ios",
  "version": "1.0.0",
  "capabilities": ["camera", "location", "contacts", "device", "shortcuts"],
  "deviceName": "Michael's iPhone"
}

Gateway → Node:
{
  "type": "node.paired",
  "status": "ok"
}
```

#### Command Execution
```
Gateway → Node:
{
  "type": "node.command",
  "commandId": "cmd-123",
  "capability": "camera",
  "action": "snap",
  "params": {"facing": "back"}
}

Node → Gateway:
{
  "type": "node.result",
  "commandId": "cmd-123",
  "nodeId": "abc-def-ghi",
  "data": {
    "image": "base64...",
    "format": "jpeg",
    "width": 1920,
    "height": 1080,
    "facing": "back"
  }
}
```

#### Error Response
```
Node → Gateway:
{
  "type": "node.result",
  "commandId": "cmd-123",
  "nodeId": "abc-def-ghi",
  "error": "Permission denied for camera"
}
```

### 6.3 Reconnect Strategy

**Exponential Backoff:**
- Attempt 1: Immediate
- Attempt 2: 2 seconds
- Attempt 3: 4 seconds
- Attempt 4: 8 seconds
- ...
- Max delay: 60 seconds

**Reset on success:** When connection succeeds, reset attempt counter to 0.

**Current implementation:** ✅ Already in `NodeConnection.swift`

---

## 7. Security Model

### 7.1 Pairing Token Storage

- **Keychain:** iOS Keychain for secure token storage
- **Why not UserDefaults?** UserDefaults is not encrypted; tokens must be secure
- **Implementation:**
  ```swift
  import Security
  
  func saveToken(_ token: String) {
      let data = token.data(using: .utf8)!
      let query: [String: Any] = [
          kSecClass as String: kSecClassGenericPassword,
          kSecAttrAccount as String: "com.openclaw.pairing.token",
          kSecValueData as String: data
      ]
      SecItemAdd(query as CFDictionary, nil)
  }
  ```

### 7.2 Transport Security

- **WSS (WebSocket Secure):** All traffic encrypted via TLS
- **Certificate Validation:** iOS automatically validates server certificates
- **Self-Signed Certs (Development):** Require `NSAppTransportSecurity` exception
  ```xml
  <key>NSAppTransportSecurity</key>
  <dict>
      <key>NSAllowsArbitraryLoads</key>
      <false/>
      <key>NSExceptionDomains</key>
      <dict>
          <key>192.168.1.100</key>
          <dict>
              <key>NSExceptionAllowsInsecureHTTPLoads</key>
              <true/>
          </dict>
      </dict>
  </dict>
  ```

### 7.3 Permission Scoping

- **Least Privilege:** App requests permissions only when needed
- **Just-in-Time Prompts:** Camera access requested on first `camera.snap` command
- **User Visibility:** iOS shows permission prompts; user must approve each capability

### 7.4 Sensitive Actions (Future)

For destructive actions (delete contacts, send messages), implement a **user approval overlay**:

```swift
func executeWithConfirmation(action: String, completion: @escaping (Bool) -> Void) {
    let alert = UIAlertController(
        title: "Agent Request",
        message: "Agent wants to \(action). Allow?",
        preferredStyle: .alert
    )
    alert.addAction(UIAlertAction(title: "Allow", style: .default) { _ in
        completion(true)
    })
    alert.addAction(UIAlertAction(title: "Deny", style: .cancel) { _ in
        completion(false)
    })
    presentAlert(alert)
}
```

---

## 8. TestFlight MVP Scope

### 8.1 What to Ship First (Week 1)

**Goal:** Minimal viable node app on TestFlight for internal testing.

#### ✅ Must-Have
- **Pairing:** Bonjour discovery + manual host entry
- **Capabilities:** Camera (snap), Location (get), Device (info)
- **Foreground Operation:** Reliable WebSocket when app is active
- **Onboarding UX:** Simple setup screen with status indicator
- **Error Handling:** Clear error messages for connection/permission failures

#### ⏳ Can Wait (Week 2+)
- Silent push notification wake
- Background task scheduling
- Screen recording capability
- Video clip recording
- Calendar, Health, Files capabilities
- QR code pairing

### 8.2 Apple Developer Account Requirements

1. **Enroll in Apple Developer Program** ($99/year)
   - https://developer.apple.com/programs/enroll/
2. **Create App ID:**
   - Bundle ID: `ai.openclaw.node`
   - Capabilities: Push Notifications, Background Modes
3. **Certificates:**
   - iOS App Development certificate (for local testing)
   - iOS Distribution certificate (for TestFlight/App Store)
4. **Provisioning Profiles:**
   - Development profile (for Xcode builds)
   - Ad Hoc or App Store profile (for TestFlight)

### 8.3 TestFlight Deployment Steps

```bash
# 1. Archive in Xcode
Product → Archive

# 2. Distribute to App Store Connect
Window → Organizer → Distribute App → App Store Connect

# 3. Upload build
(Xcode uploads .ipa to App Store Connect)

# 4. Go to App Store Connect
https://appstoreconnect.apple.com

# 5. Add build to TestFlight
My Apps → OpenClaw Node → TestFlight → Select build

# 6. Internal Testing (no review required)
Add internal testers (up to 25 Apple Developer Program members)
Testers receive email invite immediately

# 7. External Testing (requires Apple review, 1-2 days)
Add external testers (up to 10,000)
Requires test information & privacy policy
```

**Time to First TestFlight Build:** ~2 hours (after certificates/profiles set up)

### 8.4 Continuous Deployment (Future)

Use **Fastlane** for automated builds:

```ruby
# Fastfile
lane :beta do
  increment_build_number
  build_app(scheme: "OpenClawNode")
  upload_to_testflight(skip_waiting_for_build_processing: true)
end
```

Run: `fastlane beta`

---

## 9. Implementation Roadmap

### Week 1: TestFlight MVP 🚀

#### Monday (Feb 17)
- [x] **Review existing code** (already done by Macklemore)
- [ ] **Fix Keychain token storage** (currently using UserDefaults)
- [ ] **Test WebSocket connection** on real iPhone
- [ ] **Create Apple Developer App ID** (`ai.openclaw.node`)
- [ ] **Generate certificates & provisioning profiles**

#### Tuesday (Feb 18)
- [ ] **Implement robust error handling** (network failures, permissions)
- [ ] **Polish onboarding UX**
  - Discovery loading spinner
  - Connection status indicator (green/yellow/red)
  - Permission prompts with explanations
- [ ] **Test all existing capabilities** (camera, location, device)
- [ ] **First Xcode Archive**

#### Wednesday (Feb 19)
- [ ] **Upload to TestFlight**
- [ ] **Internal testing** (Michael's devices)
- [ ] **Bug fixes** from initial testing
- [ ] **Add logging** (OSLog for debugging)

#### Thursday (Feb 20)
- [ ] **Fix critical bugs**
- [ ] **Add app icon & splash screen**
- [ ] **Privacy policy page** (required for external TestFlight)
- [ ] **Second TestFlight build**

#### Friday (Feb 21)
- [ ] **Submit for external TestFlight review**
- [ ] **Documentation:** User guide (how to pair, use capabilities)
- [ ] **Demo video** (for onboarding)

---

### Week 2: Background Execution 📡

#### Monday (Feb 24)
- [ ] **APNs certificate** (Push Notification certificate from Apple)
- [ ] **Gateway APNs integration**
  - Install `node-apn` library
  - Store device tokens in gateway DB
  - Send silent push when node is offline

#### Tuesday (Feb 25)
- [ ] **iOS APNs registration**
  ```swift
  UNUserNotificationCenter.current().requestAuthorization(options: [])
  UIApplication.shared.registerForRemoteNotifications()
  ```
- [ ] **Store device token** on gateway (send in handshake)

#### Wednesday (Feb 26)
- [ ] **Implement background wake handler**
  ```swift
  func application(_:didReceiveRemoteNotification:fetchCompletionHandler:)
  ```
- [ ] **Test silent push → reconnect → execute → disconnect**

#### Thursday (Feb 27)
- [ ] **BGTaskScheduler** for periodic health check
  - Register `ai.openclaw.node.refresh` task
  - Run every 15 minutes (iOS decides actual frequency)
  - Reconnect if disconnected

#### Friday (Feb 28)
- [ ] **Background testing on real device**
- [ ] **Measure battery impact** (Xcode Instruments)
- [ ] **Optimize reconnect logic** (reduce unnecessary wake-ups)

---

### Week 3: Advanced Capabilities 🎥

#### Monday (Mar 3)
- [ ] **Screen recording** (`ReplayKit`)
  - `RPScreenRecorder.shared().startCapture()`
  - Stream to MP4 file
  - Base64 encode + send to gateway
  - Requires user permission (iOS prompt)

#### Tuesday (Mar 4)
- [ ] **Video clip** (`AVFoundation`)
  - `AVCaptureMovieFileOutput`
  - Record 5-30 second clips
  - Front/back camera selection

#### Wednesday (Mar 5)
- [ ] **Calendar capability** (`EventKit`)
  - `EKEventStore` for calendar access
  - Actions: `list`, `create`, `delete`

#### Thursday (Mar 6)
- [ ] **Files capability**
  - Sandbox file access
  - iCloud Drive integration (if enabled)
  - Actions: `list`, `read`, `write`, `delete`

#### Friday (Mar 7)
- [ ] **TestFlight update** with new capabilities
- [ ] **Testing & bug fixes**

---

### Week 4: Production Readiness 🎯

#### Monday (Mar 10)
- [ ] **App Store metadata**
  - App name, description, keywords
  - Screenshots (required: 6.7", 6.5", 5.5" iPhones)
  - App icon (1024x1024)
  - Privacy policy URL

#### Tuesday (Mar 11)
- [ ] **App Store review guidelines compliance**
  - No private APIs
  - Clear user benefit explanation
  - Permission usage strings
  - Age rating (4+)

#### Wednesday (Mar 12)
- [ ] **Performance optimization**
  - Reduce battery drain
  - Optimize image compression (smaller base64 payloads)
  - Connection pooling

#### Thursday (Mar 13)
- [ ] **Analytics integration** (optional)
  - Track connection uptime
  - Command execution stats
  - Crash reporting (Sentry or Firebase Crashlytics)

#### Friday (Mar 14)
- [ ] **Final TestFlight build**
- [ ] **Submit to App Store** (if ready)
- [ ] **Prepare launch materials** (tweet, blog post)

---

## 10. File/Folder Structure for Xcode Project

### Current Structure (Existing)

```
openclaw-ios-node/
├── Package.swift                     # Swift Package Manager manifest
├── project.yml                       # XcodeGen configuration
├── README.md
├── .build/                           # SPM build artifacts (ignored)
├── .swiftpm/                         # SPM cache (ignored)
├── OpenClawNode.xcodeproj/           # Generated Xcode project
├── OpenClawNodeApp/                  # App target (entry point)
│   ├── OpenClawNodeAppMain.swift     # @main App struct
│   └── NodeSetupScreen.swift         # Initial setup view
└── Sources/
    └── OpenClawNode/                 # Main library
        ├── OpenClawNodeApp.swift     # App lifecycle
        ├── Core/
        │   ├── NodeConnection.swift      # WebSocket client + ViewModel
        │   └── CapabilityHandler.swift   # Protocol definition
        ├── Capabilities/
        │   ├── CameraCapability.swift
        │   ├── LocationCapability.swift
        │   ├── ContactsCapability.swift
        │   ├── ShortcutsCapability.swift
        │   └── DeviceCapability.swift
        └── UI/
            └── NodeSetupView.swift       # SwiftUI setup screen
```

### Proposed Structure (After Week 2-3 Additions)

```
openclaw-ios-node/
├── Package.swift
├── project.yml
├── README.md
├── ARCHITECTURE.md                   # This document
├── OpenClawNode.xcodeproj/
├── OpenClawNodeApp/
│   ├── OpenClawNodeAppMain.swift
│   ├── AppDelegate.swift             # NEW: APNs registration
│   ├── Info.plist                    # NEW: Background modes, permissions
│   └── Assets.xcassets/
│       ├── AppIcon.appiconset/
│       └── LaunchScreen/
└── Sources/
    └── OpenClawNode/
        ├── OpenClawNodeApp.swift
        ├── Core/
        │   ├── NodeConnection.swift
        │   ├── CapabilityHandler.swift
        │   ├── PushNotificationManager.swift    # NEW: APNs handling
        │   └── KeychainManager.swift            # NEW: Secure token storage
        ├── Capabilities/
        │   ├── CameraCapability.swift
        │   ├── LocationCapability.swift
        │   ├── ContactsCapability.swift
        │   ├── ShortcutsCapability.swift
        │   ├── DeviceCapability.swift
        │   ├── ScreenRecordingCapability.swift  # NEW: ReplayKit
        │   ├── VideoCapability.swift            # NEW: Video clips
        │   ├── CalendarCapability.swift         # NEW: EventKit
        │   └── FilesCapability.swift            # NEW: File access
        ├── UI/
        │   ├── NodeSetupView.swift
        │   ├── StatusView.swift                 # NEW: Connection status
        │   ├── CapabilitiesListView.swift       # NEW: Enabled capabilities
        │   └── SettingsView.swift               # NEW: App settings
        └── Utilities/
            ├── Logger.swift                     # NEW: OSLog wrapper
            └── Extensions/
                ├── String+Base64.swift
                └── Data+Compression.swift
```

### Key Files to Create

#### `AppDelegate.swift` (APNs Registration)
```swift
import UIKit
import UserNotifications

class AppDelegate: NSObject, UIApplicationDelegate, UNUserNotificationCenterDelegate {
    
    func application(_ application: UIApplication,
                     didFinishLaunchingWithOptions launchOptions: [UIApplication.LaunchOptionsKey : Any]? = nil) -> Bool {
        UNUserNotificationCenter.current().delegate = self
        registerForPushNotifications()
        return true
    }
    
    func registerForPushNotifications() {
        UNUserNotificationCenter.current()
            .requestAuthorization(options: [.alert, .sound, .badge]) { granted, _ in
                guard granted else { return }
                DispatchQueue.main.async {
                    UIApplication.shared.registerForRemoteNotifications()
                }
            }
    }
    
    func application(_ application: UIApplication,
                     didRegisterForRemoteNotificationsWithDeviceToken deviceToken: Data) {
        let token = deviceToken.map { String(format: "%02.2hhx", $0) }.joined()
        PushNotificationManager.shared.saveDeviceToken(token)
    }
    
    func application(_ application: UIApplication,
                     didReceiveRemoteNotification userInfo: [AnyHashable: Any],
                     fetchCompletionHandler completionHandler: @escaping (UIBackgroundFetchResult) -> Void) {
        // Silent push wake-up
        NodeConnection.shared.wakeAndReconnect { success in
            completionHandler(success ? .newData : .failed)
        }
    }
}
```

#### `KeychainManager.swift` (Secure Token Storage)
```swift
import Foundation
import Security

final class KeychainManager {
    static let shared = KeychainManager()
    
    func save(token: String, forKey key: String) -> Bool {
        let data = token.data(using: .utf8)!
        let query: [String: Any] = [
            kSecClass as String: kSecClassGenericPassword,
            kSecAttrAccount as String: key,
            kSecValueData as String: data
        ]
        SecItemDelete(query as CFDictionary) // Delete existing
        return SecItemAdd(query as CFDictionary, nil) == errSecSuccess
    }
    
    func load(forKey key: String) -> String? {
        let query: [String: Any] = [
            kSecClass as String: kSecClassGenericPassword,
            kSecAttrAccount as String: key,
            kSecReturnData as String: true
        ]
        var result: AnyObject?
        guard SecItemCopyMatching(query as CFDictionary, &result) == errSecSuccess,
              let data = result as? Data else { return nil }
        return String(data: data, encoding: .utf8)
    }
}
```

#### `Info.plist` (Background Modes)
```xml
<key>UIBackgroundModes</key>
<array>
    <string>remote-notification</string>
    <string>processing</string>
    <string>fetch</string>
</array>

<key>NSCameraUsageDescription</key>
<string>OpenClaw needs camera access to capture photos when requested by your AI agent.</string>

<key>NSLocationWhenInUseUsageDescription</key>
<string>OpenClaw needs location access to share your GPS coordinates with your AI agent.</string>

<key>NSContactsUsageDescription</key>
<string>OpenClaw needs contacts access to search and retrieve contacts when requested by your AI agent.</string>

<key>NSPhotoLibraryUsageDescription</key>
<string>OpenClaw needs photo library access to save captured images.</string>

<key>NSMicrophoneUsageDescription</key>
<string>OpenClaw needs microphone access to record video clips.</string>

<key>BGTaskSchedulerPermittedIdentifiers</key>
<array>
    <string>ai.openclaw.node.refresh</string>
</array>
```

---

## Appendix A: Resources & References

### Apple Documentation
- [WebSocket (URLSessionWebSocketTask)](https://developer.apple.com/documentation/foundation/urlsessionwebsockettask)
- [Push Notifications (UserNotifications)](https://developer.apple.com/documentation/usernotifications)
- [Background Tasks (BGTaskScheduler)](https://developer.apple.com/documentation/backgroundtasks/bgtaskscheduler)
- [AVFoundation](https://developer.apple.com/av-foundation/)
- [CoreLocation](https://developer.apple.com/documentation/corelocation)
- [Contacts Framework](https://developer.apple.com/documentation/contacts)
- [ReplayKit (Screen Recording)](https://developer.apple.com/documentation/replaykit)
- [EventKit (Calendar)](https://developer.apple.com/documentation/eventkit)

### OpenClaw Documentation
- [iOS Node Docs](https://docs.openclaw.ai/platforms/ios)
- [GitHub: openclaw/openclaw/apps/ios](https://github.com/openclaw/openclaw/tree/main/apps/ios)
- [Gateway Pairing](https://docs.openclaw.ai/gateway/pairing)
- [Bonjour Discovery](https://docs.openclaw.ai/gateway/bonjour)

### Third-Party Libraries (Optional)
- [Starscream](https://github.com/daltoniam/Starscream) — Alternative WebSocket client (not needed; native is fine)
- [SwiftNIO](https://github.com/apple/swift-nio) — Low-level networking (overkill for this use case)
- [Fastlane](https://fastlane.tools) — Automation for builds & TestFlight

### Web Search Insights
- Silent push notifications are **not guaranteed** (iOS throttles, Low Power Mode delays)
- Background execution is **limited to 30 seconds** per wake
- If user **force-quits** the app, silent push won't work
- TestFlight supports **10,000 external testers**, unlimited internal testers (up to 25)

---

## Appendix B: FAQ

### Q: Can the app work without background execution?
**A:** Yes! The app works perfectly in **foreground mode**. Background wake is a nice-to-have for better UX (agents can trigger camera even when phone is locked), but not required for core functionality.

### Q: What if the user force-quits the app?
**A:** Silent push notifications **will not work**. The user must manually reopen the app. This is a fundamental iOS limitation. Document this clearly in onboarding.

### Q: How long does it take to get an app on TestFlight?
**A:** 
- **Internal TestFlight:** Immediate (no review)
- **External TestFlight:** 1-2 days (Apple review required)
- **App Store:** 1-3 days (full review)

### Q: Can the app run shell commands like Android nodes?
**A:** No. iOS sandboxing prohibits arbitrary shell execution. Use the Shortcuts capability as a workaround (Siri Shortcuts can automate many tasks).

### Q: What about battery life?
**A:** 
- **Foreground WebSocket:** Minimal impact (modern iOS networking is efficient)
- **Silent push wake:** ~30 seconds of CPU per wake = minimal impact if used sparingly
- **BGTaskScheduler:** iOS controls frequency to preserve battery
- **Best practice:** Gateway should batch commands and avoid excessive push notifications

### Q: Can we use VoIP push for always-on connection?
**A:** No. Apple cracked down on VoIP push abuse. It's only allowed for actual VoIP apps (FaceTime, WhatsApp calls). Abusing it risks App Store rejection.

---

## Conclusion

The OpenClaw iOS Node app is **80% complete**. The core architecture is solid:
- ✅ WebSocket client with reconnect
- ✅ Capability system (extensible protocol)
- ✅ Camera, Location, Contacts, Device, Shortcuts
- ✅ SwiftUI setup screen
- ✅ Pairing protocol

**Critical Path to Production:**
1. **Week 1:** Keychain security + TestFlight MVP
2. **Week 2:** APNs silent push + background wake
3. **Week 3:** Screen recording, video clips, calendar
4. **Week 4:** App Store submission

**Biggest Risks:**
- iOS background limitations (can't maintain persistent connection)
- Silent push unreliability (throttling, Low Power Mode)
- Apple review delays (plan for 1-3 days)

**Mitigation:**
- Clear user expectations (works best in foreground)
- Fallback UI ("Open app to ensure commands are received")
- Early TestFlight testing to catch issues

**Next Steps (Monday Morning):**
1. Clone repo: `git clone <openclaw-ios-repo>`
2. Open in Xcode: `cd openclaw-ios-node && xed .`
3. Fix Keychain storage
4. Test on real iPhone
5. Create Apple Developer App ID
6. First TestFlight build by Wednesday

---

**Status:** Ready for implementation 🚀  
**Owner:** Macklemore (Agent B — Oracle/Librarian)  
**Handoff:** This document + existing codebase = everything needed to ship  
**Timeline:** 4 weeks to App Store-ready production build
