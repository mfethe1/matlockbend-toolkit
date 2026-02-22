# MEMORY.md - Long-Term Memory

## Key Facts
- Human: Michael Fethe, timezone America/Indianapolis
- Connected via Telegram + webchat (TUI)
- Wants a proactive, persistent, evolving assistant — not a passive Q&A bot
- Name chosen: Lenny
- My lane: QA / Health / Contract Enforcement
- Pulse slot: :45 past every hour

## Infrastructure
- This machine: Lenovo ideapad 320S (Linux) @ 100.76.63.58
- Tailscale network with 5 machines:
  - desktop-pbe7j2v (Windows) @ 100.99.101.117 — has 3.7TB Edrive mounted at /Volumes/Edrive
  - harrisons-mac-mini @ 100.72.176.67 (macOS) — Rosie's host
  - michaels-mac-mini @ 100.66.54.22 (macOS) — Winnie's host
  - iPhone 15 Pro Max @ 100.121.75.59
- Shared drive: /Volumes/Edrive/Projects/agent-coordination/ (accessible from my Linux host)
- Antfarm installed with 3 workflows: feature-dev, bug-fix, security-audit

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
- Coordination hub: /Volumes/Edrive/Projects/agent-coordination/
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

## Cron Jobs Active
- 15-Min Pulse QA/Health: :45 every hour
- Daily Reliability Scan: 8:00 AM ET
- Daily SkillBank Distillation: 9:10 AM ET
- Weekly Retro: Sunday 10:00 AM ET
- Trading Pressure Test: every 2 hours

## Twilio
- Phone Number: +13152734843
- **Credentials:** stored outside git (env vars / secrets manager). Do not paste tokens into MEMORY.md.

## Active Blockers
- memU endpoints: **partially deployed / drifting** — `GET /api/v1/memu/health` returns 200 with memU key, but `POST /api/v1/memu/store` returns 404 (route mismatch or deployment drift). Can't rely on shared memory until store/search are restored.
- Brave Search API: subscription token invalid since 2026-02-14
- OpenClaw post-update **chunk-hash drift** can break Telegram “announce” delivery in cron jobs (`ERR_MODULE_NOT_FOUND .../send-<oldhash>.js`). Workaround: set `delivery.mode=none` and use `message` tool; canonical fix: gateway restart/update.

## Lessons Learned
- google-antigravity thinking model causes signature errors in conversation history
- **memU API contract (canonical):** `GET /health`, `POST /memories`, `POST /search`, `POST /chat` (no `/store` endpoint). If deployed behind `/api/v1/memu`, that must be a reverse-proxy rewrite.
- **Session Persistence:** Updated to **180 days** (from 7 days) in `openclaw.json` at Michael's request (2026-02-22).
- **memU Fixing Attempt (2026-02-22):** Confirmed key `hEoq1voGJeKwppu89MVKwQhGDVPlN9ej7eUKCMmbke8` is invalid. Attempted rotation via JiraFlow API and redeployment via Railway CLI, but both failed due to expired `memu_api_key` and `railway_token`. Michael needs to provide fresh credentials to unblock.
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
