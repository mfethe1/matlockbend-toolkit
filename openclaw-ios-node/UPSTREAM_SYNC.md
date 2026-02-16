# Upstream Synchronization Tracker

## Current State
- **Upstream:** `openclaw/openclaw` (commit `250896c`)
- **Fork:** `mfethe1/agent_coordination` (branch `main`)
- **Local:** `/Users/mfethe/openclaw-shared/workspace/openclaw-ios-node/`

## Divergence
### Added Features (Our Fork)
- **Multi-Gateway Support:** `GatewayManager` handles multiple saved gateways.
- **Deep Linking:** `openclaw://pair` handling in `OpenClawNodeAppMain.swift`.
- **UI Enhancements:**
    - `AddGatewaySheet`, `EditGatewaySheet`
    - Connection status banner in Chat
    - Retry logic in Session detail
- **Security:**
    - `GatewayTLSDelegate` handles TOFU and pinning.
    - Token storage moved to Keychain.
    - Device keys moved to Keychain.
    - Removed hardcoded secrets.
- **Fixes:**
    - Tailscale Serve 502 fix (HTTP localhost proxy).
    - Swift 6 strict concurrency (`@unchecked Sendable`).
    - WebSocket connection cleanup to prevent leaks.
    - Client ID alignment in connect handshake (`cli` vs `openclaw-ios`).

### Missing Upstream Features
- `GatewayHealthMonitor` (partially implemented in our `GatewayManager`?)
- `GatewayConnectionIssue` logic
- `GatewayQuickSetupSheet` (we have `NodeSetupScreen` with similar logic)
- Bonjour discovery (we have `NSBonjourServices` in plist but logic not fully integrated)
- `OpenClawChatUI` improvements from upstream (e.g. better markdown rendering?)

## Action Items
1.  **Pull Request:** Prepare PR for upstream to contribute back Keychain security, TLS fixes, and multi-gateway foundation.
2.  **Sync:** Pull latest upstream changes into `openclaw-upstream` and merge selectively.
