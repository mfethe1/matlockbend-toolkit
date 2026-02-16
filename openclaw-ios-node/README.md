# 🦞 OpenClaw iOS Node

Turn your iPhone into a full OpenClaw agent node — camera, location, contacts, shortcuts, and more, all controllable by your AI agents.

## Architecture

```
iPhone App ←→ WebSocket (WSS) ←→ OpenClaw Gateway ←→ Agents
```

The app registers as a **node** using OpenClaw's device pairing protocol. Agents use the `nodes` tool to send commands to your phone.

## Capabilities

| Capability | Actions | iOS API |
|---|---|---|
| 📸 Camera | snap (front/back), list | AVFoundation |
| 📍 Location | get | CoreLocation |
| 📇 Contacts | search, list | Contacts |
| ⚡ Shortcuts | run (by name) | URL Scheme |
| 📱 Device | info, clipboard, haptic, torch | UIKit |

## Setup

### Prerequisites
- Xcode 15+ (for building)
- iOS 16+ device
- OpenClaw gateway running

### Build & Run
1. Open `OpenClawNode.xcodeproj` in Xcode (TODO: generate)
2. Select your iPhone as target
3. Build & Run
4. In the app: enter your gateway URL + pairing token
5. Tap Connect — your phone is now an agent node!

### QR Pairing (coming soon)
Run `openclaw devices pair --qr` on your gateway to generate a QR code.
Scan it in the app to auto-configure.

## Project Structure

```
Sources/OpenClawNode/
├── Core/
│   ├── NodeConnection.swift      # WebSocket client + command routing
│   └── CapabilityHandler.swift   # Protocol for all capabilities
├── Capabilities/
│   ├── CameraCapability.swift    # Photo capture
│   ├── LocationCapability.swift  # GPS location
│   ├── ContactsCapability.swift  # Address book
│   ├── ShortcutsCapability.swift # Siri Shortcuts bridge
│   └── DeviceCapability.swift    # Battery, clipboard, torch, haptics
└── UI/
    └── NodeSetupView.swift       # SwiftUI setup/status screen
```

## Security

- All traffic encrypted via WSS
- Pairing requires explicit token exchange
- Per-capability permissions (iOS system prompts)
- Sensitive actions require user approval overlay

## Roadmap

- [ ] QR code pairing
- [ ] Calendar (EventKit) capability
- [ ] HealthKit capability
- [ ] Background execution (BGTaskScheduler)
- [ ] Push notification channel (APNs)
- [ ] File access (iCloud + app sandbox)
- [ ] Voice channel (Speech framework)
- [ ] App Store / TestFlight distribution

## License

Part of the OpenClaw ecosystem. MIT License.
