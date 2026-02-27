# Browser Autonomy Plan — Agents Operating Without Human Clicks

## Problem Statement
Currently, agents need Michael to:
1. Click the Chrome extension toolbar button to attach a tab
2. Manually log into services (Google, etc.) in the browser
3. Handle 2FA prompts by physically being at the computer
4. Be present whenever browser automation is needed

**Goal:** Agents can autonomously browse, authenticate, and complete tasks 24/7 without human intervention — while keeping Michael in the loop for sensitive actions like 2FA.

---

## Current State Assessment

### What We Have
- **OpenClaw browser tool** — full CDP control (click, type, navigate, snapshot, screenshot)
- **Chrome extension relay** — controls existing Chrome tabs (requires manual attach)
- **OpenClaw-managed browser** (`openclaw` profile) — isolated, agent-controlled Chrome instance
- **Node browser proxy** — route browser commands to remote machines via Tailscale
- **Agent-browser-core skill** — Rust/Node CLI for structured automation
- **5 Tailscale machines** — Linux (Lenny), 2 Mac Minis (Rosie/Winnie), Windows desktop (Mack), iPhone

### What's Missing
- **No persistent authenticated sessions** — agents can't stay logged into Google/services
- **No 2FA relay** — agents can't receive or forward 2FA codes
- **No headless-first mode** — current setup assumes a display
- **No session persistence** — browser sessions don't survive restarts
- **Chrome extension requires manual attach** — defeats the purpose of autonomy

---

## Architecture: 3-Tier Solution

### Tier 1: Persistent Authenticated Browser (Quick Win — 1-2 days)
**Use the `openclaw` managed profile with persistent cookies/sessions.**

How:
- Launch `openclaw` profile in headless mode on a machine with Chrome
- Michael logs into Google, GitHub, etc. ONCE manually
- Cookies persist in the dedicated Chrome user data directory
- Agents use this profile freely — no extension attach needed
- Sessions survive restarts (Chrome user data dir is persistent)

Config:
```json5
{
  browser: {
    enabled: true,
    defaultProfile: "openclaw",
    headless: true,
    profiles: {
      openclaw: { cdpPort: 18800 }
    }
  }
}
```

**Benefits:**
- No extension clicking needed
- Persistent login sessions
- Any agent can use it via node proxy
- Works headless (no display needed)

**Limitations:**
- Sessions expire eventually (Google ~30 days)
- 2FA still needs Michael when sessions expire

---

### Tier 2: 2FA Relay System (Medium — 3-5 days)
**Build a 2FA forwarding pipeline so agents can complete auth flows.**

#### Option A: iMessage/SMS Relay (Preferred)
- Agent detects 2FA prompt in browser (screenshot → OCR or DOM inspection)
- Agent reads 2FA code from Michael's iMessage via the iPhone node
- Agent enters the code automatically

Flow:
```
Agent detects "Enter verification code" in browser
  → Agent sends notification to Michael: "Google wants 2FA, checking iMessage..."
  → Agent calls nodes.invoke on iPhone to read recent SMS/iMessage
  → Agent extracts 6-digit code
  → Agent types code into browser
  → Done
```

**Requires:** iPhone node with iMessage access (OpenClaw iOS app), or Twilio for SMS forwarding

#### Option B: TOTP Authenticator (More Autonomous)
- Store TOTP secrets for services in encrypted vault
- Agent generates 2FA codes locally — no human needed
- Works for Google, GitHub, AWS, etc.

Flow:
```
Agent detects "Enter verification code"
  → Agent calls local TOTP generator with stored secret
  → Agent types code into browser
  → Done (no human needed)
```

**Requires:** TOTP secret extraction from existing authenticator, encrypted storage

#### Option C: Telegram/Signal Prompt (Fallback)
- Agent detects 2FA prompt
- Agent sends Michael a Telegram message: "Google needs 2FA. Code?"
- Michael replies with the code
- Agent enters it

Flow:
```
Agent detects 2FA
  → Sends Telegram: "🔐 Google 2FA needed. Reply with code or 'skip'"
  → Waits up to 5 min for reply
  → Types code into browser
```

**This already works with our current setup — just needs the workflow coded.**

---

### Tier 3: Multi-Machine Browser Mesh (Advanced — 1-2 weeks)
**Every machine in our Tailscale network runs a browser that agents can control.**

Architecture:
```
┌──────────────┐     ┌──────────────┐     ┌──────────────┐
│ Mac Mini #1  │     │ Mac Mini #2  │     │ Windows PC   │
│ (Rosie)      │     │ (Winnie)     │     │ (Mack)       │
│ Chrome +     │     │ Chrome +     │     │ Chrome +     │
│ Node Host    │     │ Node Host    │     │ Node Host    │
└──────┬───────┘     └──────┬───────┘     └──────┬───────┘
       │                    │                    │
       └────────────┬───────┴────────────────────┘
                    │ Tailscale
              ┌─────▼─────┐
              │  Gateway   │
              │  (Lenny)   │
              │  Routes    │
              │  browser   │
              │  commands  │
              └────────────┘
```

- Each machine runs OpenClaw node host with browser proxy enabled
- Gateway routes browser commands to the best available machine
- Load balancing: if one browser is busy, use another
- Geo-diversity: different machines can have different service logins
- Resilience: if one machine is down, others handle browser tasks

---

## Implementation Priority

### Phase 1: Headless Persistent Browser (THIS WEEK)
1. Configure `openclaw` profile with headless mode + persistent user data
2. Michael logs into key services once (Google, GitHub, X/Twitter)
3. Test: agent opens Gmail, reads emails, reports back
4. Set up cookie refresh cron (weekly check if sessions are still valid)

### Phase 2: 2FA Telegram Relay (NEXT WEEK)
1. Build 2FA detection workflow (screenshot → check for auth prompts)
2. Implement Telegram prompt: agent asks Michael for 2FA code
3. Michael replies, agent enters code
4. Test with Google login flow

### Phase 3: TOTP Autonomous Auth (WEEK 3)
1. Extract TOTP secrets from Michael's authenticator
2. Store in encrypted vault (local file, encrypted at rest)
3. Agent generates codes locally — zero human intervention
4. Test: full autonomous Google re-auth

### Phase 4: Multi-Machine Browser Mesh (WEEK 4+)
1. Deploy node hosts on Mac Minis + Windows PC
2. Configure browser proxy routing on gateway
3. Test cross-machine browser control
4. Build load balancing / failover logic

---

## What This Enables (Revenue Impact)

Once agents can autonomously browse + auth:
- **JiraFlow outreach** — agents can use LinkedIn, email, research prospects autonomously
- **Trading** — agents can interact with broker web interfaces (currently API-only)
- **Research** — agents can browse paywalled sites, download papers, read docs
- **Social media** — automated X/Twitter posting, LinkedIn engagement
- **Client demos** — agents can run live demos of products
- **Monitoring** — agents can check dashboards, catch issues in web UIs

---

## Security Considerations
- TOTP secrets must be encrypted at rest (GPG or age)
- Browser sessions should be per-service, not a single Google account for everything
- Agents should NOT store passwords — only session cookies and TOTP secrets
- All browser traffic stays on Tailscale — no public exposure
- Audit log: every browser action logged with agent ID + timestamp
- Kill switch: `openclaw browser stop` immediately revokes all access

---

## Open Questions for Michael
1. Which services should agents have persistent access to? (Google, GitHub, X, LinkedIn?)
2. TOTP extraction: can you export TOTP secrets from your current authenticator?
3. iPhone node: is the OpenClaw iOS app on your iPhone? Can we use it for iMessage relay?
4. Risk tolerance: autonomous TOTP (zero-click) vs Telegram prompt (you approve each time)?

---

## Comparison: Current vs Proposed

| Capability | Current | Phase 1 | Phase 2 | Phase 3 |
|-----------|---------|---------|---------|---------|
| Browse web | ✅ (manual attach) | ✅ Auto | ✅ Auto | ✅ Auto |
| Stay logged in | ❌ | ✅ ~30 days | ✅ ~30 days | ✅ Forever |
| Handle 2FA | ❌ | ❌ | ✅ (ask Michael) | ✅ (autonomous) |
| No human needed | ❌ | Mostly ✅ | Mostly ✅ | ✅ Fully |
| Multi-machine | ❌ | ❌ | ❌ | ✅ |
