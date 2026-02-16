# OpenClaw iOS Node — Product Roadmap

## Vision
A secure, always-connected AI agent on every iPhone. Connect to your personal agent network, delegate tasks across distributed gateways, and integrate with your entire digital life — banking, health, productivity — all with enterprise-grade security.

## Phase 1: Core (NOW — Week of Feb 16)
- [x] WebSocket connection to gateway (v2 protocol, Ed25519 signed handshake)
- [x] Device pairing flow
- [x] Capability declaration (camera, location, contacts, device, shortcuts)
- [ ] **Background connection** (BGProcessingTask + push notifications to wake)
- [ ] **Real capability handlers** (CoreLocation, AVFoundation camera, Contacts framework)
- [ ] **Chat UI** — conversation view to talk to agents from the app
- [ ] **Auto-reconnect** on network change / app foreground
- [ ] **Persistent settings** (gateway URL, token saved to Keychain)
- [ ] **Node naming** via gateway (`openclaw nodes rename`)

## Phase 1.5: Siri + Health + Music (Week 1-2) ⭐ HIGH IMPACT
- [ ] **App Intents / Siri** — "Hey Siri, ask OpenClaw to check my email"
- [ ] **HealthKit integration** — read blood glucose (CGM), insulin delivery, carbs, heart rate
- [ ] **Diabetes assistant** — proactive bolus suggestions based on BG + location + meal patterns
- [ ] **Music control** — MediaPlayer framework (play/pause/skip/playlist), Spotify SDK
- [ ] **Chat UI** — full conversation interface within the app
- [ ] **Proactive notifications** — agent-triggered alerts (BG rising, calendar reminder, etc.)
- [ ] **Shortcuts bridge** — expose agent actions as Shortcuts, trigger other app Shortcuts
- [ ] **Calendar/Reminders** — EventKit read/write integration

## Phase 2: Multi-Agent & Live Feed (Week 2)
- [ ] **Multi-gateway support** — connect to N gateways simultaneously
- [ ] **Agent activity feed** — real-time view of what agents are doing
- [ ] **Task delegation UI** — assign tasks to specific agents/gateways
- [ ] **Push notifications** — agent alerts, task completions, urgent messages
- [ ] **Siri integration** via App Intents ("Hey Siri, ask Macklemore to check my email")

## Phase 3: Security & Identity (Week 3)
- [ ] **Secure Enclave key storage** — move Ed25519 private key to hardware
- [ ] **Biometric auth** (Face ID / Touch ID) for sensitive operations
- [ ] **Certificate pinning** for gateway connections
- [ ] **End-to-end encryption** for agent ↔ node messages
- [ ] **Audit logging** — every command received/executed, tamper-proof
- [ ] **Identity verification** — prove device ownership cryptographically

## Phase 4: Financial Integration (Week 4+)
- [ ] **Plaid API integration** — link bank accounts securely
- [ ] **Zero-knowledge architecture** — credentials never leave device
- [ ] **Financial chat** — "How much did I spend on food this month?"
- [ ] **Budget alerts** — agents monitor spending patterns
- [ ] **Multi-account aggregation** — unified view across all banks
- [ ] **PCI DSS compliance path** for handling financial data

## Phase 5: Managed Cloud / App Store (Month 2)
- [ ] **One-tap onboarding** — Sign in with Apple → gateway provisioned automatically
- [ ] **Subscription tiers** ($0.99 / $4.99 / $14.99)
- [ ] **Gateway provisioning API** — auto-spin containers on Railway/Fly.io
- [ ] **App Store submission** — TestFlight first, then public release
- [ ] **Model selection** — Simple "Smart / Smarter / Smartest" toggle
- [ ] **Bring-your-own-key** discount tier

## Phase 5.5: Enterprise Integrations & Compliance
- [ ] **Microsoft Graph API** — Teams, Outlook, OneDrive, PowerPoint, Excel
- [ ] **Google Workspace** — Gmail, Drive, Docs, Sheets, Calendar (partially done via gog)
- [ ] **Slack integration** — Bot API + Events
- [ ] **SSO / SAML / OAuth2** — Okta, Azure AD, Google Workspace identity
- [ ] **Admin dashboard** — user management, permission controls, usage monitoring
- [ ] **Full audit logging** — every agent action timestamped, tamper-proof, exportable
- [ ] **DLP guardrails** — prevent data exfiltration, configurable per-org policies
- [ ] **SOC2 Type II certification** — via Vanta/Drata, ~3 month process
- [ ] **HIPAA readiness** — for health data use cases (BAA, encryption at rest)
- [ ] **Self-hosted enterprise mode** — runs in customer's VPC/cloud, no data leaves perimeter

## Phase 6: Enterprise & Distributed Networks
- [ ] **Multi-tenant gateways** — isolated agent networks per org
- [ ] **Cross-gateway task routing** — delegate across distributed network
- [ ] **Compute optimization** — route tasks to cheapest/fastest available agent
- [ ] **Admin dashboard** — manage agents, users, permissions
- [ ] **SSO / SAML** integration
- [ ] **Compliance** — SOC2, HIPAA-ready for health data

## Architecture Principles
1. **Security first** — every feature must pass a threat model review
2. **Zero-trust** — never trust the network, always verify
3. **Privacy by design** — sensitive data stays on-device unless explicitly shared
4. **Graceful degradation** — app works offline, reconnects automatically
5. **Open protocol** — gateway protocol is documented, any client can connect

## Revenue Model
- **B2C**: App Store subscription ($0.99–$14.99/mo) + managed hosting
- **B2B/Enterprise**: Self-hosted gateways + per-seat licensing
- **API credits**: Bulk-buy from providers, mark up ~30%
- **Premium integrations**: Banking, health, enterprise connectors
