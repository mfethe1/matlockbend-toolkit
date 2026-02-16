# Upstream Sync Strategy

## Architecture
- **Upstream:** `openclaw/openclaw` → `apps/ios/` (official iOS app)
- **Our fork:** `openclaw-ios-node/` (Talon - multi-gateway fleet management)
- **Upstream clone:** `openclaw-upstream/` (local mirror for diffing)

## What We Add (Unique to Talon)
- `GatewayManager.swift` — Multi-gateway fleet orchestrator
- `GatewayConnection.swift` — RPC client with TLS TOFU + Tailscale support
- `DashboardView.swift` — Fleet overview + Add Gateway sheet
- `SessionsView.swift` — Cross-gateway unified session browser
- `CronView.swift` — Cross-gateway cron management
- `ActivityView.swift` — Live activity feed
- `Models.swift` — Shared data models
- Live Activities + Dynamic Island (from Talon commit)
- HealthKit background wake (from Talon commit)
- Siri App Intents (from Talon commit)

## What Upstream Has That We Should Pull
| Feature | Upstream File | Priority |
|---------|--------------|----------|
| Bonjour gateway discovery | `Gateway/GatewayDiscoveryModel.swift` | High |
| TLS pinning (OpenClawKit) | `OpenClawKit/GatewayTLSPinning.swift` | Done ✅ (reimplemented) |
| Gateway health monitor | `Gateway/GatewayHealthMonitor.swift` | High |
| Canvas (web views) | `RootCanvas.swift`, `Model/NodeAppModel+Canvas.swift` | Medium |
| Screen recording | `Screen/ScreenController.swift` + `ScreenRecordService.swift` | Medium |
| Voice/talk mode | `Voice/TalkModeManager.swift` + `VoiceWakeManager.swift` | Medium |
| Photo library | `Media/PhotoLibraryService.swift` | Low |
| Calendar/Reminders | `Calendar/`, `Reminders/` | Low |
| Motion/pedometer | `Motion/MotionService.swift` | Low |
| Settings tab | `Settings/SettingsTab.swift` | Medium |
| Chat UI (OpenClawChatUI) | `OpenClawKit/OpenClawChatUI/` | High |
| Onboarding wizard | `Onboarding/GatewayOnboardingView.swift` | Medium |
| Connection issues UI | `Gateway/GatewayConnectionIssue.swift` | High |
| Quick setup sheet | `Gateway/GatewayQuickSetupSheet.swift` | High |

## Sync Process
1. `cd openclaw-upstream && git pull` — get latest upstream
2. Diff upstream changes: `git diff HEAD~10 -- apps/ios/`
3. Cherry-pick relevant changes into our codebase
4. Keep our multi-gateway layer on top

## PR Strategy (Contributing Back)
1. Fork `openclaw/openclaw` on GitHub
2. Branch: `feature/multi-gateway-fleet`
3. Port our fleet management files into upstream structure
4. Mark as AI-assisted per CONTRIBUTING.md
5. Target maintainer: @obviyus (Ayaan Zaidi - iOS app) or @mbelinky (Mariano - iOS + Security)

## Last Upstream Sync
- **Date:** 2026-02-16
- **Commit:** 250896c (fix: correct contradictory test name)
- **Notable new files:** `GatewayConnectionIssue.swift`, `GatewayQuickSetupSheet.swift`
