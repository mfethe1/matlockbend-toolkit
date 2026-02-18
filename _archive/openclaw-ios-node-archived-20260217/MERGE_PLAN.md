# OpenClaw iOS Node App — Upstream Merge Plan

**Date:** 2026-02-16  
**Author:** Rosie (Agent C)  
**Upstream:** `/openclaw-upstream/apps/ios/` + `/openclaw-upstream/apps/shared/OpenClawKit/`  
**Ours:** `/openclaw-ios-node/OpenClawNodeApp/`

---

## Architecture Differences

| Aspect | Upstream | Ours |
|--------|----------|------|
| Gateway model | Single gateway via `GatewayConnectionController` + `GatewaySettingsStore` | Multi-gateway via `GatewayManager` + `NodeConnectionManager` |
| State management | `@Observable` (Observation framework) + `@Environment` | `@ObservableObject` + `@EnvironmentObject` |
| Chat | Full `OpenClawChatUI` package (13 files, ~3.2k LOC) with SSE streaming, markdown, sessions | Simple 156-LOC `ChatView.swift` with basic bubbles |
| Onboarding | 4-file wizard (QR scan, auto-detect, manual, step-by-step) | `NodeSetupScreen.swift` (paste link / manual fields) |
| Health monitoring | `GatewayHealthMonitor` (timer + timeout + failure threshold) | `HealthHandler.swift` (simpler polling) |
| Connection issues | `GatewayConnectionIssue` enum with `.detect(from:)` parser | Ad-hoc status strings in `ConnectionDoctor` |
| Package deps | `OpenClawKit` SPM package (shared across macOS/iOS) | No external package deps |

---

## Priority-Ordered Merge Plan

### P0 — Highest UX Impact (Do First)

#### 1. Adopt `GatewayConnectionIssue` enum
- **File:** `GatewayConnectionIssue.swift` (71 LOC)
- **Action:** Copy directly, no adaptation needed
- **Why:** Replaces our ad-hoc error string parsing in `ConnectionDoctor` and `GatewayConnection` with structured error detection. Enables smart auto-recovery (token missing → re-pair, network → retry).
- **Effort:** Small (~1 hour)

#### 2. Adopt QR Scanner for pairing
- **File:** `QRScannerView.swift` (96 LOC)
- **Action:** Copy with minor adaptation
- **Adaptation needed:**
  - Import `VisionKit` (already available on iOS 16+)
  - Needs `GatewayConnectDeepLink` and `DeepLinkParser` types from upstream — either adopt them or write a thin adapter that extracts `host/port/token/role` from the QR payload
  - Our `NodeSetupScreen` currently uses paste-based setup codes; add QR as an alternative input method
- **Why:** Mike currently has to copy-paste pairing links. QR scan from `openclaw pair qr` is 10x faster.
- **Effort:** Medium (~2-3 hours including deep link types)

#### 3. Upgrade Chat UI (Phase 1 — bubble styling + markdown)
- **Files to adopt:**
  - `ChatTheme.swift` (174 LOC) — copy directly (cross-platform, works on iOS)
  - `ChatMessageViews.swift` (616 LOC) — copy with adaptation
  - `ChatMarkdownRenderer.swift` (90 LOC) + `ChatMarkdownPreprocessor.swift` (51 LOC) — copy directly
  - `AssistantTextParser.swift` (139 LOC) — copy directly (thinking block extraction)
- **Adaptation needed:**
  - Our `ChatBubble` is 30 LOC of basic rounded rects. Upstream has proper tail shapes, max-width constraints, themed colors. Replace ours entirely.
  - Our `ChatMessage` model needs to align with `OpenClawChatMessage` (add `role`, `toolCalls`, `thinkingContent` fields)
  - Markdown rendering requires adding `cmark` or similar dependency — check if upstream uses a specific markdown parser
- **Why:** Chat is the primary interaction surface. Markdown rendering + proper styling = dramatic UX improvement.
- **Effort:** Medium-Large (~4-6 hours)

### P1 — Important (Do Second)

#### 4. Adopt `GatewayHealthMonitor`
- **File:** `GatewayHealthMonitor.swift` (85 LOC)
- **Action:** Copy directly
- **Adaptation:** Wire into our `GatewayManager` — replace our `HealthHandler`'s polling logic with this configurable monitor (supports timeout, max failures, clean start/stop)
- **Needs:** `AsyncTimeout` utility from OpenClawKit
- **Effort:** Small (~1-2 hours)

#### 5. Upgrade Chat UI (Phase 2 — full ViewModel + transport)
- **Files to adopt:**
  - `ChatViewModel.swift` (630 LOC) — needs significant adaptation
  - `ChatTransport.swift` (45 LOC) — protocol, copy directly
  - `ChatComposer.swift` (489 LOC) — copy with adaptation
  - `ChatView.swift` (507 LOC) — copy with adaptation
  - `ChatModels.swift` (332 LOC) — copy directly
  - `ChatSessions.swift` (40 LOC) + `ChatSheets.swift` (69 LOC) — copy directly
  - `ChatPayloadDecoding.swift` (9 LOC) — copy directly
- **Adaptation needed:**
  - **Transport layer:** Upstream uses `OpenClawChatTransport` protocol with SSE streaming. We need to implement this protocol backed by our `GatewayConnection` WebSocket. This is the biggest piece of work.
  - **Multi-gateway:** Upstream assumes one active gateway. Our transport impl needs to route messages to the correct gateway from `GatewayManager`.
  - **Observation framework:** Upstream uses `@Observable` (iOS 17+). Our app already targets iOS 17+ so this is fine, but we'll need to migrate our `@ObservableObject` patterns.
- **Why:** Full streaming responses, session management, abort, attachments, tool call visualization.
- **Effort:** Large (~8-12 hours)

#### 6. Onboarding Wizard
- **Files to adopt:**
  - `OnboardingWizardView.swift` (852 LOC) — needs significant adaptation
  - `OnboardingStateStore.swift` (52 LOC) — copy with adaptation
  - `GatewayOnboardingView.swift` (354 LOC) — copy with adaptation
- **Adaptation needed:**
  - Upstream's wizard assumes single gateway. Our multi-gateway `GatewayManager` needs an "add gateway" flow vs "initial setup" flow.
  - Upstream references `NodeAppModel`, `GatewayConnectionController`, `GatewayDiscoveryModel` — we'd need to either adopt these types or write adapters to our `NodeConnectionManager` / `GatewayManager`.
  - Auto-detect (Bonjour/mDNS discovery) is cool but lower priority than QR/manual for Tailscale setups.
- **Why:** Polished first-run experience, but our current `NodeSetupScreen` works. This is a "nice to have" upgrade.
- **Effort:** Large (~6-10 hours)

### P2 — Nice to Have (Do Later)

#### 7. Additional Gateway infrastructure
- `GatewayConnectionController.swift` — their main connection orchestrator
- `GatewaySettingsStore.swift` — persistent connection config  
- `GatewayDiscoveryModel.swift` — Bonjour/mDNS discovery
- `GatewayServiceResolver.swift` — DNS-SD resolution
- `TCPProbe.swift` — raw TCP connectivity check
- `GatewayQuickSetupSheet.swift` — quick setup UI
- `GatewayTrustPromptAlert.swift` — trust prompt for new gateways
- `KeychainStore.swift` — their keychain wrapper
- `GatewaySetupCode.swift` — setup code parsing
- `GatewayConnectConfig.swift` — connection config model

**These files are tightly coupled to each other and to their single-gateway architecture.** Adopting them means either:
- (a) Rewriting our `GatewayManager` + `GatewayConnection` to use their patterns, or
- (b) Cherry-picking individual utilities (TCPProbe, KeychainStore, SetupCode parsing)

**Recommendation:** Cherry-pick utilities as needed. Don't wholesale adopt their connection layer — our multi-gateway architecture is a feature, not a bug.

---

## Dependencies Required

### From OpenClawKit package:
| Type | Location | Needed By |
|------|----------|-----------|
| `GatewayConnectDeepLink` | OpenClawKit core | QR Scanner |
| `DeepLinkParser` | OpenClawKit core | QR Scanner |
| `AsyncTimeout` | OpenClawKit core | Health Monitor |
| `OpenClawChatMessage` | OpenClawChatUI | Chat UI |
| `OpenClawChatTransport` | OpenClawChatUI | Chat UI |
| `OpenClawPendingAttachment` | OpenClawChatUI | Chat Composer |
| `OpenClawChatEventPayload` | OpenClawChatUI | Chat ViewModel |
| `OpenClawAgentEventPayload` | OpenClawChatUI | Chat ViewModel |
| `OpenClawPlatformImage` | OpenClawKit core | Chat theme |
| `ChatMarkdownVariant` | OpenClawChatUI | Chat View |

### Options for dependency management:
1. **Add OpenClawKit as SPM dependency** — cleanest, but pulls in all of OpenClawKit (macOS code too). May need conditional compilation.
2. **Copy needed source files** — more work upfront but zero coupling. Recommended for types we only need a few of.
3. **Hybrid** — Add OpenClawKit SPM dep, use `#if canImport` for iOS-only paths.

**Recommendation:** Option 2 for P0 items (copy the 5-10 types we need). Evaluate Option 1 when doing P1 chat upgrade — at that point we're adopting enough of OpenClawChatUI that the full package makes sense.

---

## Breaking Changes & Conflicts

| Change | Impact | Mitigation |
|--------|--------|------------|
| `@ObservableObject` → `@Observable` | All views using `@EnvironmentObject` must switch to `@Environment` | Do this migration as a single PR before chat UI upgrade |
| `ChatMessage` model replacement | Our simple model loses `agentName` field, gains `role`, `toolCalls`, `thinking` | Map `agentName` to upstream's `senderName` or similar |
| `NodeSetupScreen` + QR scanner | `NodeSetupScreen` stays but gains QR button; no breakage | Additive change |
| `HealthHandler` → `GatewayHealthMonitor` | Different API surface | Keep `HealthHandler` as adapter initially |
| `ConnectionDoctor` diagnostic steps | No conflict — `GatewayConnectionIssue` is complementary | Use both: Doctor for diagnostics, Issue enum for runtime detection |

---

## Recommended Execution Order

```
Week 1: P0 items (2-3 days)
  ├── Day 1: GatewayConnectionIssue + QR Scanner + deep link types
  ├── Day 2: Chat bubble styling (Theme + MessageViews + Markdown)
  └── Day 3: Wire up + test on device

Week 2: P1 items (3-4 days)  
  ├── Day 1: @Observable migration across app
  ├── Day 2-3: ChatViewModel + Transport protocol implementation
  └── Day 4: Health Monitor + integration testing

Week 3+: P2 items (as needed)
  └── Cherry-pick utilities, consider full OnboardingWizard
```

---

## Quick Wins (< 1 hour each)

1. Copy `GatewayConnectionIssue.swift` → use `.detect(from:)` in `ConnectionDoctor`
2. Copy `ChatTheme.swift` → apply colors to existing `ChatBubble`
3. Copy `AssistantTextParser.swift` → extract thinking blocks from agent responses
4. Add QR scan button to `NodeSetupScreen` (even before full scanner, just `UIPasteboard` QR detection)
