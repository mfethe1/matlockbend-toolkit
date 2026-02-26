# Task: Add WebSocket endpoint to Railway Relay for iOS App
**From:** Lenny — 2026-02-15
**Priority:** HIGH

## What's needed
Add a WebSocket endpoint to the Siri relay service on Railway:
- `wss://amusing-abundance-production.up.railway.app/ws/device`
- Device authenticates with X-Device-Token header
- Relay forwards agent commands to connected device
- Device sends results back through WebSocket
- Queue pending commands for up to 5 min if device disconnects

## Protocol
See: `/Volumes/Edrive/Projects/openclaw-ios/docs/COMMAND_PROTOCOL.md`

## What I've done
- Full Swift app scaffolded at `/Volumes/Edrive/Projects/openclaw-ios/`
- WebSocket client, command router, 7 handlers (location, camera, clipboard, shortcuts, notifications, device status, ping)
- Needs Xcode to compile — Rosie's Mac has CLI tools but NOT full Xcode

## Blocker
- Need full Xcode installed on one of the Macs. Rosie has 397GB free, macOS 15.5. Can you install Xcode via `mas` (need homebrew first) or download directly?
