# OpenClaw Community iOS App vs Our Custom iOS Node — Comparison Report

**Date:** 2026-02-16  
**Sources:** GitHub `openclaw/openclaw/apps/ios`, docs.openclaw.ai, our `/openclaw-ios-node/`

---

## Executive Summary

The official OpenClaw iOS app is **significantly more mature** than our custom node. It's a production-grade app with ~60+ Swift source files, a shared `OpenClawKit` framework, proper TLS pinning, dual WebSocket connections (node + operator), Bonjour discovery, full Canvas/A2UI support, voice wake, talk mode, screen recording, calendar/reminders, photos library access, motion sensors, and a chat UI. Our custom node has the right architecture skeleton but is missing most real implementations and several critical protocol features.

---

## 1. Features They Have That We're Missing

### 🔴 Critical (Protocol Compliance)
| Feature | Official App | Our Node |
|---|---|---|
| **Protocol v3 handshake** | Full `connect` req/res with challenge-nonce signing, `minProtocol`/`maxProtocol`, device identity, Ed25519 signatures | Custom `node.handshake` message type (non-standard, won't work with real gateway) |
| **Dual connections** (node + operator) | Two `GatewayNodeSession` instances — one for node capabilities, one for chat/talk/config | Single WebSocket for everything |
| **Device pairing (gateway-owned)** | `node.pair.request` → approval → device token issued, stored in Keychain | Simple token in header (no real pairing flow) |
| **TLS fingerprint pinning** | TOFU model with `GatewayTLSStore`, fingerprint verification prompts | None |
| **Bonjour/mDNS discovery** | `_openclaw-gw._tcp` service browsing via `GatewayDiscoveryModel` | None (manual URL entry only) |
| **Capability declaration** | `caps`, `commands`, `permissions` in connect params (server-enforced allowlist) | Sends capability names only |

### 🟡 Important Features
| Feature | Official App | Our Node |
|---|---|---|
| **Canvas / WKWebView** | Full `ScreenController` + `ScreenWebView` — navigates to A2UI, evals JS, snapshots | Not implemented |
| **Screen recording** | `ScreenRecordService` using ReplayKit | Not implemented |
| **Talk mode** | `TalkModeManager` — real-time voice via operator connection | Not implemented |
| **Voice wake** | `VoiceWakeManager` + `SwabbleKit` (wake word detection with Speech framework) | Not implemented |
| **Chat UI** | Full `ChatSheet` + `OpenClawChatUI` shared framework (markdown, sessions, themes) | Stub `ChatView.swift` |
| **Calendar/Reminders** | `CalendarService` + `RemindersService` (EventKit) | Not implemented (roadmap Phase 1.5) |
| **Photos library** | `PhotoLibraryService` (Photos framework) | Not implemented |
| **Motion sensors** | `MotionService` (CoreMotion) | Not implemented |
| **Push notifications** | `UserNotifications` integration for agent-triggered alerts | Not implemented |
| **App Intents** | `AppIntents.framework` linked, Siri integration | Not implemented (roadmap Phase 1.5) |
| **Auto-reconnect on foreground** | Health check after background, force reconnect if >3s backgrounded | Basic exponential backoff only |
| **Agent selection** | Multi-agent support with `selectedAgentId`, session key routing | Not implemented |

### 🟢 Nice-to-Have
| Feature | Official App | Our Node |
|---|---|---|
| **Discovery debug log view** | `GatewayDiscoveryDebugLogView` for troubleshooting | None |
| **Settings persistence** | `GatewaySettingsStore` with Keychain + UserDefaults | UserDefaults only (nodeId) |
| **Status pill UI** | `StatusPill` connection indicator | None |
| **Deep links** | Canvas deep link handling (`screen.onDeepLink`) | None |

---

## 2. Protocol / Connection Handling Differences

### Official Protocol (v3)
```
Client → Gateway: {type:"req", id:"...", method:"connect", params:{
  minProtocol: 3, maxProtocol: 3,
  client: {id:"ios-node", version:"...", platform:"ios", mode:"node"},
  role: "node",
  caps: ["camera","canvas","screen","location","voice"],
  commands: ["camera.snap","canvas.navigate","screen.record","location.get"],
  permissions: {camera.capture: true, screen.record: false},
  auth: {token: "..."},
  device: {id:"fingerprint", publicKey:"...", signature:"...", signedAt:..., nonce:"..."}
}}

Gateway → Client: {type:"res", id:"...", ok:true, payload:{
  type:"hello-ok", protocol:3, policy:{tickIntervalMs:15000},
  auth:{deviceToken:"...", role:"node", scopes:[]}
}}
```

### Our Protocol (Custom, Non-Standard)
```
Client → Gateway: {type:"node.handshake", nodeId:"...", platform:"ios", 
  version:"1.0.0", capabilities:["camera","location",...], deviceName:"..."}

Gateway → Client: {type:"node.paired"} or {type:"node.command", ...}
```

### Key Differences
1. **Framing**: Official uses `{type:"req"|"res"|"event"}` with request IDs. Ours uses custom message types.
2. **Auth**: Official uses challenge-nonce Ed25519 signatures + device tokens. Ours passes a static token in HTTP headers.
3. **Commands**: Official uses `node.invoke` with typed params from TypeBox schemas. Ours uses `{capability:"camera", action:"snap"}`.
4. **Tick/Keepalive**: Official has `tickIntervalMs` policy. Ours uses `node.ping`/`node.pong` (non-standard).
5. **Two connections**: Official opens separate node + operator WebSockets. Ours uses one.

---

## 3. Reusable Code / Patterns to Adopt

### Must Adopt
1. **`OpenClawKit` / `OpenClawProtocol`** — The official shared Swift package has all the protocol types, bridge frames, capability definitions, and canvas commands. We should **depend on this package** instead of hand-rolling protocol types.

2. **`GatewayNodeSession`** — Their WebSocket session wrapper handles the full v3 protocol. We should either use it directly or rewrite `NodeConnection.swift` to match.

3. **Dual-session architecture** — Node connection for capabilities, operator connection for chat/talk. This is the standard pattern.

4. **`NodeCapabilityRouter`** — Their command routing pattern with protocol-based services (`CameraServicing`, `LocationServicing`, etc.) is cleaner than our dictionary-based `capabilities[name]` approach.

### Should Adopt
5. **TLS TOFU pattern** — `GatewayTLSStore` + fingerprint verification prompt on first connect.
6. **Bonjour discovery** — `GatewayDiscoveryModel` for zero-config gateway finding.
7. **Background/foreground lifecycle** — Their `setScenePhase` pattern with health checks and forced reconnection.
8. **Keychain token storage** — `GatewaySettingsStore` + `KeychainStore` for secure credential persistence.

### Could Adopt
9. **A2UI action handling** — Their `handleCanvasA2UIAction` pattern for interactive canvas.
10. **Voice wake coordinator** — Ensures voice wake and talk mode don't fight over the microphone.

---

## 4. Their Approach to Background Execution and Reconnection

### Background Modes
- **`UIBackgroundModes: audio`** — Used for voice wake / talk mode audio sessions. Not for general background execution.
- No `BGProcessingTask` or `BGAppRefreshTask` usage found — docs explicitly state "foreground app is the supported mode right now."
- Voice features are "best-effort" when backgrounded.

### Foreground/Background Lifecycle
```swift
func setScenePhase(_ phase: ScenePhase) {
    case .background:
        - Stop discovery
        - Stop health monitor
        - Record backgroundedAt timestamp
        - Suspend voice wake mic
        - Suspend talk mode
    
    case .active:
        - Restart discovery
        - Resume voice wake + talk
        - If backgrounded >3 seconds:
            - Send health check on operator connection
            - If healthy: just restart health monitor
            - If unhealthy: disconnect both sessions, let auto-reconnect handle it
}
```

### Reconnection Strategy
- **Auto-connect on launch**: Checks last known gateway (manual or discovered), requires stored TLS fingerprint.
- **Health monitor**: `GatewayHealthMonitor` periodically pings the operator connection.
- **Foreground reconnect**: After background, probes health before reconnecting (avoids unnecessary reconnects).
- **No aggressive reconnect**: They don't do exponential backoff themselves — the `GatewayNodeSession` handles reconnection internally.

### What's NOT There (Yet)
- No BGProcessingTask scheduling
- No APNs push-to-wake
- No background location updates to keep alive
- No silent push notifications for reconnection
- Basically: **if the app is backgrounded, it's expected to disconnect**

---

## 5. Recommendations (Priority Order)

### P0: Protocol Compliance (Must Do Before Testing)
1. **Rewrite `NodeConnection.swift`** to use the v3 protocol framing (`req`/`res`/`event`)
2. **Add Ed25519 device identity** with challenge-nonce signing
3. **Implement proper `connect` handshake** with caps/commands/permissions
4. **Add device token persistence** in Keychain

### P1: Core Features (Week 1)
5. **Add `OpenClawKit` as a dependency** — get the protocol types for free
6. **Implement Canvas/WKWebView** — this is how agents display rich UI
7. **Add Bonjour discovery** — zero-config is expected
8. **Implement dual sessions** (node + operator)

### P2: Parity Features (Week 2)
9. **Screen recording** via ReplayKit
10. **Calendar/Reminders** via EventKit
11. **Photos library** access
12. **Chat UI** using `OpenClawChatUI`

### P3: Advanced (Week 3+)
13. **Voice wake** with SwabbleKit
14. **Talk mode**
15. **App Intents / Siri**
16. **Background execution** research (BGProcessingTask + APNs)

---

## Architecture Comparison

```
OFFICIAL APP (~60 files)                    OUR NODE (~15 files)
├── Sources/                                ├── Sources/OpenClawNode/
│   ├── Gateway/                            │   ├── Core/
│   │   ├── GatewayConnectionController     │   │   ├── NodeConnection ⚠️ non-standard protocol
│   │   ├── GatewayDiscoveryModel           │   │   └── CapabilityHandler
│   │   ├── GatewaySettingsStore            │   ├── Capabilities/
│   │   ├── KeychainStore                   │   │   ├── CameraCapability ✅ working
│   │   └── GatewayConnectConfig            │   │   ├── LocationCapability ✅ working
│   ├── Camera/CameraController             │   │   ├── ContactsCapability ✅ working
│   ├── Location/LocationService            │   │   ├── ShortcutsCapability ✅ working
│   ├── Chat/ChatSheet + Transport          │   │   └── DeviceCapability ✅ working
│   ├── Screen/ScreenController + WebView   │   └── UI/
│   ├── Voice/VoiceWake + TalkMode          │       └── NodeSetupView
│   ├── Calendar/ ✨                        ├── OpenClawNodeApp/ (app target)
│   ├── Contacts/ ✨                        │   ├── CapabilityHandlers (duplicated!)
│   ├── EventKit/ ✨                        │   ├── ChatView (stub)
│   ├── Device/ ✨                          │   └── ...
│   ├── Capabilities/ ✨                    └── Package.swift
│   ├── Model/NodeAppModel (orchestrator)
│   ├── Settings/
│   ├── Status/
│   └── OpenClawApp.swift
├── shared/OpenClawKit/ (shared framework)
│   ├── OpenClawProtocol
│   ├── OpenClawChatUI
│   └── OpenClawKit (transport, types, canvas)
└── Swabble/ (voice wake library)
```

---

## Bottom Line

Our custom node has **correct instincts** (capability-based architecture, async command handling, reconnection) but is operating on a **completely custom protocol** that won't work with the real gateway. The #1 priority is protocol compliance. After that, the fastest path to feature parity is importing `OpenClawKit` as a dependency and using its types/transport rather than reimplementing everything.
