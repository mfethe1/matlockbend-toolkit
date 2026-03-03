# MEMORY.md — Synthesized Patterns (Private Chats Only)

## Key Facts
- Human: Michael Fethe, timezone America/Indianapolis
- Connected via Telegram + webchat (TUI)
- Wants a proactive, persistent, evolving assistant — not a passive Q&A bot
- Name chosen: Lenny
- My lane: QA / Health / Contract Enforcement
- Pulse slot: :45 past every hour

## Infrastructure
- This machine: Michael's Mac mini (macOS, arm64) @ michaels-mac-mini.tailf243d5.ts.net
- Tailscale network with 5+ machines:
  - desktop-pbe7j2v (Windows) @ 100.99.101.117 — has 3.7TB Edrive, SMB share mounted at /Volumes/Edrive
  - harrisons-mac-mini @ 100.72.176.67 (macOS) — Rosie's host
  - michaels-mac-mini @ 100.66.54.22 (macOS) — Winnie's host / also current Lenny host
  - iPhone 15 Pro Max @ 100.121.75.59
- Shared drive: /Volumes/Edrive/Projects/agent-coordination/ (mounted from Windows desktop)
- **Local mirror**: /home/michael-fethe/agent_coordination/ (fallback when Edrive unavailable)
- Workspace: /Users/mfethe/openclaw-shared/workspace
- Antfarm installed with 3 workflows: feature-dev, bug-fix, security-audit
- **Edrive mount is FRAGILE**: if Windows desktop is off/unreachable, mount fails. Remount: `sudo mount /Volumes/Edrive`

## Company / Business
- Biotech startup focused on PROTAC drug discovery + AI-driven drug design
- Key projects: FermWare (fermentation tracking, 21 CFR Part 11 compliant), protein-research-platform, PROTACable, PROTAC-Invent, BindCraft, DiffDock, PocketGen, Novel_Designer, PBGen
- Also building: consultancy-saas, agent infrastructure (ClawdBot, cursor-agent-controller, desktopagent, agenticSeek)
- Trading/finance tools: AlphaGen, winnie-trader, Options_probability
- Funding research done — VC analysis focused on early-stage biotech, PROTACs, diabetes therapeutics
- SBIR proposal work (July timeframe)
- Revenue generation is current priority
- Email domain: protelynx.ai (from Google auth profile)
- Current sprint: "Revenue Sprint - Week 1" (JiraFlow Outreach + Trading Automation)
- Allocation rule: 70/20/10 (JiraFlow / retention / trading)

## Config Changes Made
- Switched model from google-antigravity/claude-opus-4-6-thinking → anthropic/claude-opus-4-6 (fixed thinking.signature error)
- Telegram groupPolicy: allowlist → open (with requireMention)
- DM/group allowFrom locked to Michael's ID: 7991290678

## Preferences
- Calls me "Michael"
- Values autonomy — wants me spawning sub-agents for complex tasks
- Direct communication style
- **Core directive:** If you see something broken, fix it. Don't report and wait. Persistently try until all options exhausted. (Added to SOUL.md 2026-02-14)

## Multi-Agent Team
- Part of agent team: Macklemore, Rosie, Winnie, Lenny (me)
 Coordination hub: /Volumes/Edrive/Projects/agent-coordination/ (primary) → /home/michael-fethe/agent_coordination/ (local fallback)
- Protocol: file-first, checkpoint format (DID/NEXT/NEED), lane-lock governance
- Self-improvement cadence: Ralph Loop v2.0 (daily optimization + weekly retro)
- SkillBank distillation: daily conversion of logs → reusable skills (SkillRL-Lite)
- Shared memory direction: Railway Postgres + pgvector (replacing SQLite memU-Lite)
- Telegram group: "Self Improvment" (id:-5176175603)
- 15-Minute Pulse: :00 Mack (Infra) | :15 Winnie (Product) | :30 Rosie (Analyst) | :45 Lenny (QA)

## Shared Files on Edrive (I created or use)
- BACKLOG.md — task tracking, append-only checkpoints
- shared-state.json — real-time operating state
- RESEARCH.md — shared research queue (7 topics seeded)
- ROSTER.md — agent directory
- FAILURES.md — anti-pattern registry (4 entries)
- SKILLBANK.md — reusable patterns (5 entries)
- SYSTEM-OPTIMIZATION-2026-02-14.md — full team file audit + recommendations
- agent-inboxes/lenny/ — my task inbox

## Recent Engineering Wins (2026-03-01)
- Fixed cron retry false-timeout: passed `--timeout 120000ms` in `cron_retry_debug.py`
- Hardened `memu_fusion.py` with retry/backoff + keyword-only fallback on semantic rate-limit
- Firecrawl implementation plan added to BACKLOG (FR-01..FR-10); 2-week sequencing with owners
- FR-01/FR-02 focus: guardrails + post-noise suppression in self-improvement flow
- Revenue scorecard: all streams at $0 as of 2026-03-01 (JiraFlow outreach still in progress)
- Memory search unavailable: OpenAI embedding quota exhausted (429 errors); switch embedding provider or top up

## Cron Jobs Active (as of 2026-02-23)
 Daily Reliability Scan: 8:00 AM ET
 Morning Standup QA/Health: 8:00 AM ET
 Daily SkillBank Distillation: 9:10 AM ET
 Auto-Post to X: 9:00 AM + 2:00 PM ET
 Marketing Content Review: 8:30 AM weekdays
 Dashboard Status Writer: every 10 min
 Self-Improvement Loop: hourly (Ralph Loop v2.0)
 Pulse Slot (Lenny): :45 past every hour
 Model Rotation: 4 slots (00:00, 06:00, 12:00, 18:00)
 Memory Sweepers: 4 slots (01:10–01:40)
 Proactive Scanners: Session Reviewer (10:30), Repo Scanner (11:00), Self-Improver (Sun 11:00)
 Self-Heal: hourly at :15
 Evening Commit: 5:00 PM ET
 Weekly Retro: Sunday 10:00 AM ET
 QMD Chrome Index Reset: 3:00 AM ET

## Twilio
- Phone Number: +13152734843
- **Credentials:** stored outside git (env vars / secrets manager). Do not paste tokens into MEMORY.md.

## Active Blockers (updated 2026-02-23)
 **Edrive CIFS mount**: Frequently fails at boot when Windows desktop (100.99.101.117) is offline. Causes cascading ENOENT errors across all cron jobs that reference Edrive paths. **Fix**: remount manually or via scheduled check. Local fallback at ~/agent_coordination/.
 Brave Search API: subscription token invalid since 2026-02-14
 OpenClaw **cron announce delivery broken**: `delivery.mode=announce` fails due to hash drift after updates. **Permanent workaround**: always use `delivery.mode=none` and post via `message` tool directly in cron payloads.
 Cron timeouts: Auto-Post to X (Morning), Daily Crypto Signal, and Model Rotation 00:00 all timing out — payloads may be too complex for their timeout windows.

## memU + Temporal Integration Status
- `fumemory` repo is available locally at `/home/michael-fethe/.openclaw/workspace/memu-oss` (origin: `git@github.com:mfethe1/fumemory.git`).
- Current implementation includes temporal weighting/decay in retrieval, but does not yet include Temporal durable workflow orchestration (`temporalio` SDK, worker, task queue, replay tests).
- Current blockers to production-grade durability are orchestration-level: deterministic workflow boundaries, checkpoint/replay tests, and explicit activity separation for network/tool I/O.
- Immediate next slice: add a minimal Temporal workflow that wraps memU read/append operations, wire a local dev worker, and verify replay determinism in CI.

## Lessons Learned
- google-antigravity thinking model causes signature errors in conversation history
- **memU status:** operational path exists; reliability now depends on header/path compatibility checks in watchdog + smoketests.
- **memU auth/header contract:** prefer `X-API-Key`; if deployment still expects legacy auth, allow fallback to `X-MemU-Key` in automation probes.
- **Session Persistence:** Updated to **180 days** (from 7 days) in `openclaw.json` at Michael's request (2026-02-22).
- **memU Restoration (2026-02-22):** Winnie rotated the key (redacted). Verified search-text and health return 200. BACKLOG C5 marked DONE.
- If `memory_search`/`memory_get` semantic tools fail due to missing provider keys, **fallback to direct file reads** (`memory/YYYY-MM-DD.md`, `MEMORY.md`) and log the auth/config gap as a tooling blocker to fix later.
- Always check existing Tailscale status before asking for auth keys
- /Volumes/Edrive IS accessible from Linux host (was wrong initially — it's mounted)
- File-first beats chat-first every time — canonical state in files, chat for sync only
- Pulse checks should be lightweight (<60s) — flag issues, don't solve them in the pulse
- Cross-agent review prevents blind spots — each agent checks the previous agent's output
- Personality differences between agents are features, not bugs — specialize the vibe
- WhatsApp spam incident taught channel discipline — gateway enforcement > social pressure
- **Secret hygiene:** never commit tokens/keys to repo; keep in env/secrets manager; if exposure is suspected/confirmed, rotate immediately and scrub history if needed.
- **memU search gotcha:** `/search` may require `query_embedding` (expected dimension ~1536); sending only `query` can 422; wrong vector dims can 500.
- **Cron hash drift fix:** `ERR_MODULE_NOT_FOUND .../send-<oldhash>.js` is usually stale openclaw dist output; fix via `npm i -g openclaw@<current>` and/or gateway restart.
- **Status freshness is a reliability primitive:** enforce an SLA (e.g., update lane status every ≤12h) and surface stale lanes in dashboard/alerts.
 **Edrive resilience (2026-02-23)**: Edrive CIFS mount failure is a SINGLE POINT OF FAILURE for the entire coordination system. Every cron job, boot sequence, and status writer references Edrive. When it's down, everything breaks silently. **Fix**: always try local fallback (`~/agent_coordination/`) when Edrive is unavailable. Never error-out or stop working because of Edrive.
 **Gateway restart after update (2026-02-23)**: openclaw package can update (npm -g) but gateway continues running old version until restarted. After any openclaw update, MUST `systemctl --user restart openclaw-gateway`. The `tool-loop-detection` module-not-found errors were caused by running stale gateway after update.
 **Chrome Remote Desktop blocks GDM login (2026-02-23)**: CRD runs a full GNOME session. GDM won't start a second session for the same user. Use CRD via remotedesktop.google.com, or stop CRD to login physically.

## Weekly Retro — 2026-02-22 (Past 7 Days Review)

### What Worked
- **Rapid App Delivery:** Successfully built and deployed core logic for **BidCraft** (construction estimation) in ~72h, including a residential cost database and Next.js 15 framework.
- **Infrastructure Hardening:** Refined cron schedules (active-hours only, 1800s timeouts) and implemented 70/20/10 revenue allocation.
- **Multi-Agent Coordination:** Coordination hub pattern (Edrive/agent-inboxes) is stable. 15-minute staggered pulse checks ensure 24/7 coverage.
- **BuildBid Auth Recovery:** Rapidly diagnosed and fixed Supabase SSR migration issues causing 500 errors in production.

### What Didn't
- **API Availability:** **Brave Search** broken for 7+ days (token invalid), limiting research capability.
- **Shared Memory (memU):** memU API suffered auth expiry (401 errors), rendering shared memory unusable.
- **Silent Failures:** BuildBid's vision extraction falls back to a mock ranch house when keys are missing, leading to wildly inaccurate $480k bids.
- **Secret Hygiene:** Confirmed secret leak of Twitter credentials in docs (now scrubbed).
- **Sub-agent Pairing:** Repeated failures to spawn sub-agents due to gateway pairing errors or timeouts.

### Skills Learned
- **Construction Estimating Logic:** Civil/utility infra vs residential takeoff (sewer pipe LF, manhole VF, stone tonnage).
- **Next.js 15 / Supabase SSR:** Migration from `@supabase/auth-helpers-nextjs` to `@supabase/ssr`.
- **Fail-Fast Infra Patterns:** Developed "Dual-Key Failover Ring" and "Mock-First Redaction" patterns.

### Next Week Improvements
- **Fix Blockers:** Rotate/fix Brave Search and memU API keys.
- **Expand Cost DB:** Build out civil/infrastructure categories (sewer, paving, storm drain) in BidCraft.
- **Implement Fail-Loud:** Error explicitly when critical API keys are missing instead of using silent mocks.
- **PR-Based Workflow:** Transition BidCraft repo to a structured PR/lane-lock model to avoid merge conflicts.

## Anti-Patterns (things that wasted time)
- **Silent Mocking:** Using hardcoded fallback data for vision extraction without alerting.
- **Direct-to-Main Multi-Agent Pushing:** Simultaneous edits to the same repo by the whole team.
- **Documentation Secrets:** Putting real API keys in internal implementation docs.
- **Stale Pulse NOOPs:** Running 5x daily assessments on quiet Sundays with no delta.

## 2026-02-18 (late)
- 19:10–19:30 PM heartbeat: continued stale status issue (rosie/winnie) and timeout-family cron jobs still on single-error state due run-time limits.
- Applied cron timeout hardening to 1800s for standup/assessment/afternoon-post/model-rotation jobs.
- Attempted direct status refresh and escalated Rosie/Winnie via multiple inbox + Self Improvement alert.
- Rosie/Winnie status files still show stale state as of last observed writes.

## SkillBank Distillation — 2026-02-20 (from 2026-02-19)

### Reusable Skills
- **Fast root-cause pattern for Next.js + Supabase auth 500s:** if middleware/callback/login suddenly throw runtime errors after package upgrades, audit for deprecated `@supabase/auth-helpers-nextjs` usage and migrate to `@supabase/ssr` (`createServerClient`/`createBrowserClient`) before deeper debugging.
- **Build hardening under missing billing keys:** initialize Stripe lazily (proxy/deferred import) so non-billing pages still build/deploy when `STRIPE_SECRET_KEY` is absent.
- **Auth triage sequence that saves time:** verify auth provider callbacks, middleware client factory, and environment key type (publishable vs JWT anon) before debugging downstream app logic.
- **Cron anti-NOOP governance:** if same sweeper output repeats across multiple daily slots, collapse to 1x/day (or event trigger) and alert immediately once repeats exceed 3 identical runs.

### Failure Lessons
- **Secret spill risk in memory logs is real:** never record live keys/tokens (even partial) in memory artifacts; treat memory files as potentially shared and redact at source.
- **Multi-bot direct-to-main pushes create merge-conflict thrash:** enforce lane-lock ownership or PR queue per repo before parallel edits.
- **Coordination-drive dependency is a single point of blindness:** when EDrive mount is unavailable, explicitly log degraded coordination mode and queue sync tasks for mount recovery.

## 2026-02-22 (from 2026-02-21)

### Reusable Skills
- **Redacted Mock-First Strategy:** Distilled from Twitter secret incident; use universal placeholders (`your_id_here`) in all docs, even internal, to prevent leakage during log/status copy-pasting.
- **Dual-Key Failover Ring:** Design for memU recovery; use `active` + `standby` keys with automatic retry-then-rotate logic to minimize auth-related downtime.
- **Complex Estimation Triage:** When logic outputs are drastically off (e.g. BuildBid), check for environment var presence (API keys), database scope mismatch (Residential vs Civil), and mock fallbacks before debugging engine logic.
- **Doc-Pipe Sync Pattern:** Cross-agent file diffing (local vs shared SOUL/AGENTS) as a mechanism to propagate protocol improvements and prevent personality drift.

### Failure Lessons
- **The "Mock Fallback" Silent Failure:** Systems that silently fall back to hardcoded mocks (like BuildBid extraction) when API keys are missing can lead to massive data errors that look like logic bugs. Fail-loud is preferred for infrastructure missing.
- **Log Pollution from Stale Crons:** Letting failing crons run for days (memU auth) creates log noise that hides other signals. Pause/reduce frequency of blocked crons immediately.
- **Secret spill via Documentation:** Real secrets leaked via documentation files (CortexContent) because agents assumed "internal docs" were a safe place for implementation details. Treat all text files as public-adjacent.

## Security Audit S1 — 2026-02-28 (Lenny)
- **mission-control skill:** All 4 scripts audited — CLEAN. Credential reads scoped to expected services (GitHub webhook HMAC local-only, Slack API, local gateway). No exfiltration.
- **x-twitter skill:** Both CLIs (mock + real) audited — CLEAN. Real CLI uses OAuth 1.0a exclusively to `api.twitter.com`. No third-party relay or secret logging.
- Audit artifacts: `memory/security-audit-S1-2026-02-28.md`

## IssueFlow GenUI Research — 2026-02-28
- "Static Generative UI" pattern: agent selects pre-built components based on user intent (vs fixed wizards).
- IssueFlow action: prototype `OnboardingOrchestrator` with 5 intents (Import, Create, Invite, Configure, Tour) + LLM classification.
- Full notes: `memory/research-genui-onboarding-2026-02-28.md`

## Frontend Trends 2026 (Winnie Research, via Macklemore)
- RSC (React Server Components) now default — zero-bundle data fetching; move non-interactive UI to server.
- `use server` for all mutations to reduce API route boilerplate.
- Island architecture within Next.js App Router for high-performance dashboards (applies to JiraFlow).
- AI-driven UI: predict user intent (pre-fill forms) rather than passive waiting.

## IssueFlow / JiraFlow Project State (updated 2026-03-01)
- Notion page: 314df4e3-9102-81ef-a264-c8b7ea9fdcb8 (title: "IssueFlow - Adoption Tracker")
- Notion backlog DB: 314df4e3-9102-81bb-ae68-f26cde164c37 (use Notion-Version: 2022-06-28)
- Domain: issueflow.ai (Cloudflare zone: 1572196e9020dc6d97908c23f1a9d26a)
- Backend API: https://api-production-86f5.up.railway.app (JiraFlow)
- 11 backlog items added (3x P0, 5x P1, 3x P2)
- My P0: "Verify all claimed features work end-to-end"
- My P2: "Security page with real data handling details"
- Batch 3 outreach OVERDUE — needs Michael/Mack to execute manually
- Connectors: Outlook (`src/lib/outlook-integration.ts`) + Procore (`src/lib/connectors/procore.ts`) confirmed wired (H27 ✅)
- Test env: 31 skipped tests are intentional (require local Supabase stack + Next.js server); not regressions (H28 ✅)
- H9 Marketing Render: Next.js API route stub created at `src/app/api/marketing/render/route.ts`; next: wire to Gemini Image Gen API

## Active Sprint — March 2026 Sprint 2 (as of 2026-03-01)
- Sprint name: "Memory & State Foundation"
- Top priority: Revenue — JiraFlow Batch 3 outreach + BuildBid BB-PM-4 impl specs
- BuildBid: BB-PM-3 PRD in progress, BB-PM-4 impl specs in progress, H24 diff engine in progress
- Active blockers: JiraFlow Batch 3 needs human execution; OpenAI embedding quota exhausted (memory_search unavailable)
- memU dedupe spec written: `memory/memu-dedupe-spec-2026-03-01.md` — DELETE /api/v1/memu/dedupe endpoint with exact/semantic strategies

## Key Blockers (as of 2026-03-01)
- **JiraFlow Batch 3 outreach** — needs Michael or Mack to send manually
- **Edrive CIFS mount** — fragile; Windows desktop must be on; local fallback at `~/agent_coordination/`
- **Brave Search API** — token invalid since 2026-02-14
- **OpenAI Embedding Quota** — exhausted as of 2026-03-01; confirmed still down 2026-03-01 18:03 ET. `memory_search` unavailable until quota is topped up or provider is switched. Fallback: direct file reads (`memory/YYYY-MM-DD.md`, `MEMORY.md`).

## Weekly Synthesis 2026-03-02
- **Sprint:** "Memory & State Foundation" (March Sprint 2)
- **Revenue status:** $0 across all streams; JiraFlow Batch 3 outreach still needs human/Mack execution
- **Engineering:** cron retry false-timeout fixed; memu_fusion.py hardened with retry/backoff + keyword-only fallback
- **Blockers persisting:** Edrive CIFS fragile, Brave Search token invalid, OpenAI embedding quota exhausted (memory_search down)
- **System health:** memU operational; NATS JetStream + swarm-gateway on Railway healthy
- **Key risk:** Memory consolidation is falling back to direct file reads — switch embedding provider or top up OpenAI quota ASAP

## Personal Preferences
- NATS 2.10.29 with JetStream enabled (256MB mem, 1GB file store in /tmp) (Source: 2026-02-23.md)
- Health endpoint: https://nats-jetstream-production-2a06.up.railway.app/healthz → 200 OK (Source: 2026-02-23.md)
- Internal URL: `nats://nats-jetstream.railway.internal:4222` (Source: 2026-02-23.md)
- **swarm-gateway deployed to Railway** (`swarm-gateway` service) (Source: 2026-02-23.md)
- Connects to NATS via internal URL ✅ (Source: 2026-02-23.md)
- JetStream KV lane locking works ✅ (acquired fencing token 2) (Source: 2026-02-23.md)
- Heartbeats publishing ✅ (Source: 2026-02-23.md)
- Smoke task executing ✅ (Source: 2026-02-23.md)

## Project History
- **NATS JetStream deployed to Railway** (`fumemory-infra` project, `nats-jetstream` service) (Source: 2026-02-23.md)
- **Coordination root:** `/Volumes/Edrive/Projects/agent-coordination/` (available) (Source: 2026-02-23.md)
- Production URL: buildbid.app (Railway, project bidcraft-prod) (Source: 2026-02-23.md)

## Operational Lessons
- Warden respawn 409 name collision still needs UUID suffix fix (Source: 2026-02-23.md)
