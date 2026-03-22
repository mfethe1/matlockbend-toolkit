# 🦅 Talon — Multi-Gateway AI Command Center for iOS

**Your phone as an AI agent's eyes, ears, and hands.**

Talon is a premium iOS client that connects to multiple [OpenClaw](https://github.com/openclaw/openclaw) gateways simultaneously, providing a unified command center for your AI agent fleet.

## What makes Talon different

Unlike chat-only AI apps, Talon turns your iPhone into a live capability node AND a fleet monitoring dashboard:

- **📊 Multi-Gateway Dashboard** — Monitor 10-20+ OpenClaw gateways from one screen
- **💬 Session Browser** — Browse all active sessions across all gateways, deep dive into any conversation
- **⏰ Cron Manager** — View and manage scheduled jobs across your fleet
- **📸 Node Capabilities** — Camera, location, contacts, health data, calendar, reminders available to agents
- **🗣️ Voice Wake + Talk Mode** — Hands-free agent interaction
- **🖥️ Canvas** — Agents can display rich UI on your phone
- **🔔 Push-to-Wake** — Async command queue that works WITH iOS, not against it
- **❤️ HealthKit Integration** — Blood glucose, heart rate, steps shared with agents
- **🎙️ Siri Integration** — "Hey Siri, ask my agent to check my email"
- **📱 Live Activities** — Agent status on your Lock Screen and Dynamic Island

## Architecture

Talon is built on the official OpenClaw iOS app foundation (OpenClawKit + OpenClawProtocol + OpenClawChatUI) with these additions:

- `GatewayManager` — Multi-gateway WebSocket pool with unified views
- `GatewayConnection` — Full RPC client for each gateway (sessions, chat, cron, snapshot)
- `PushCommandQueue` — Async command queue with APNS wake + interactive notifications
- `HealthKitBackgroundService` — Free background wake-ups via health data observer queries
- `AgentLiveActivity` — Lock Screen + Dynamic Island presence
- `TalonAppIntents` — Siri shortcuts for agent interaction

## Background Execution Strategy

iOS kills background apps. Instead of fighting this, Talon works WITH iOS:

1. **APNS silent push** — Gateway sends push when it has queued commands (2-30s latency)
2. **HealthKit observer** — Free wake-ups every ~5 min for health-aware users (Apple Watch, CGM)
3. **Interactive notifications** — "Agent needs your camera — tap to allow" (secure by design)
4. **Command queue** — Gateway queues commands while phone sleeps, app drains on wake
5. **Live Activities** — Persistent status on Lock Screen without waking the app

## Building

Requires:
- Xcode 16+ / Swift 6.0
- iOS 18.0+
- [XcodeGen](https://github.com/yonaskolb/XcodeGen) (`brew install xcodegen`)

```bash
cd talon-ios
xcodegen generate
open Talon.xcodeproj
```

## Compatible with OpenClaw

Talon connects to any OpenClaw gateway via the v3 WebSocket protocol. It is not the official OpenClaw app — it's a premium third-party client focused on multi-gateway fleet management.

*"ChatGPT is an app you talk to. Talon is an app your AI talks through."*
