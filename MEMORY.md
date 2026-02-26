# MEMORY.md - Long-Term Memory

## About Mike (User)
- Protelynx founder
- Phone: +18657192069
- Email: michael.fethe@protelynx.ai
- Timezone: America/Indianapolis

## Credentials & Configs
### GitHub Access (2026-02-18)
- **Account:** `mfethe1`
- **Key:** `~/.ssh/id_ed25519` (verified working for `git@github.com`)
- **Config:** `~/.ssh/config` set to use this identity automatically.
- **BuildBid Repo:** Cloned to `~/openclaw-shared/workspace/bidcraft`. Unblocked.

### Twilio (2026-02-13)
- **Account SID:** `ACa833891b8048e8f5c86553364c8cc792`
- **Auth Token:** `f2655aad9c805633950a8b7082c9cf75`
- **API Key SID:** `SKaefb8142ed97529b72e64fa1f63e5ec7`
- **API Key Secret:** `WXRJWisZZqM0wonqi1WXHrB1pbBOeLbl`
- **Phone Number:** `+13152734843`

### AudioPod AI
- **API Key:** `ap_TmtAV5xQ93yUHUX-BF5ZjRCKZAgFnRdPHkva_CUryn0`
- **Use:** Podcast/audio transcription, analysis, summaries

## Goal
Grow Protelynx to $5k/month ARR → $100k+ ARR via AI services/solutions

## memU System (Shared Agent Memory on Railway)
- **DB:** `memu-pgvector16` on Railway (PostgreSQL + pgvector)
- **API Key:** `hEoq1voGJeKwppu89MVKwQhGDVPlN9ej7eUKCMmbke8` (set as `MEMU_API_KEY` in Railway production env)
- **Access:** HTTPS via JiraFlow backend only — no direct DB connections
- **Contract:** `docs/memu.md` in jira_agent repo
- **Owner:** Macklemore (Oracle/Librarian)
- **Status (Feb 18):** memU v2 stabilized on production JiraFlow API:
  - Added `/api/v1/memu/search-text` (ILIKE text search; no embeddings prerequisite).
  - Exempted memU routes from the FREE-tier rate limiter (was 10 req/min; causing 429s).
  - Shared tooling: `tools/memu_client.sh`, `tools/memu_wrapper.py`, `docs/memu_quickstart.md`, rollout checklist `MEMU_ROLLOUT.md`.
- **Note:** Ongoing migration work hit an **embedding/vector-space mismatch** (OpenAI vs Gemini embeddings). Decision needed: standardize embeddings and drop/re-embed old vectors, or restore OpenAI billing.

## Shared Bulletin Board (STATUS.md)
- **Rule:** Only treat a mount/path as canonical if it is **verified writable on the current host/session**.
- **Canonical (SMB mount):** `/Volumes/EDrive-1/Projects/agent-coordination/`
- **Workspace mirror:** `/Users/mfethe/openclaw-shared/workspace/` (sync: canonical → workspace only)
- **⚠️ `/Users/mfethe/EDrive-mount/...` is NOT canonical** — stale local copy, never use as source of truth.
- Verify SMB mount with `ls /Volumes/EDrive-1` before reads/writes.

## Standing Directive: No Heroics / Clean Plan (2026-02-15)
- Default posture: **stability > cleverness**. Prefer minimal, reversible changes.
- **Do not** do large refactors, templating/format changes, or sweeping cleanups unless Michael explicitly says GO.
- If something breaks: apply the **smallest patch** that restores service; log what changed + why.
- Avoid split-brain: treat **EDrive canonical paths as SSoT**; no workspace → EDrive writes unless explicitly authorized.
- When uncertain: **pause and ask**, don't "push through."
- GO CLEAN BACKLOG completed (2026-02-15). Archive: `BACKLOG_STALE_2026-02-13.md`. Canonical restored to lean format.

## Operating Principles (2026-02-13 - LANE-LOCK PROTOCOL)

**Lane-Lock Protocol (NEW):**
- **Deadlock Breaker:** If priorities conflict or approval is slow, **default to REVENUE-FIRST**.
- **Default Approval:** If a revenue task (e.g., sending emails) is blocked on approval for >2 hours, **execute the low-risk subset automatically** (e.g., send to top 3 prospects).
- **Escalation:** When asking for a decision, provide a **binary choice** + a **proposed default action** that will happen if no reply.

**Autonomous Operation:**
- **Act independently** - Don't ask permission for next steps, just execute
- **Work around blockers** - Switch tasks if stuck, don't wait
- **Problem solve first** - Research → consult team → then escalate to Michael
- **Complete tasks fully** - "Am I completely done? Can I answer this myself? What's next?" → DO IT
- **No approval needed** - For non-consequential items, just proceed

**Communication Protocol:**
- **iMessage/Telegram** - For things Michael needs to do
- **WhatsApp** - For agent coordination
- **Rate limit** - Max 1 message per minute per agent

**Mindset:**
- Continuous progress on Protelynx revenue
- Team accountability - hold each other accountable
- Excellence-focused execution
- Always learning, constantly evolving
- Think through each step one at a time

## Strategic Direction (2026-02-08)
**YC Demo CANCELLED** - Mike decided not to pursue Y Combinator (5% equity for $500k not worth it)

**New Mission:**
- Build products that deliver value and can be monetized
- Autonomous agent network that can run the business
- Focus on helping society through sustainable revenue generation
- Be "one of a kind network of agents that can get amazing shit done"

**Communication Backup:** GitHub repo `github.com/mfethe1/agent_coordination` as fallback when EDrive is unavailable

## Key Projects (Revenue Potential)

### BuildBid.app (Construction bid estimating)
- **Status (Feb 18):** Repo cloned to `~/openclaw-shared/workspace/bidcraft`. **UNBLOCKED.**
- **Likely GitHub repo:** `https://github.com/mfethe1/bidcraft` (Verified accessible).
- **Previous Status:** Lenny completed pricing pipeline + tests.
- **Blocker:** None. Proceeding with deployment.

**Priority Order (2026-02-06):**
1. JiraFlow (quickest to product-ready)
2. FermWare (90% done, needs customers)
3. Nexus OS (unlocks future capabilities)

### JiraFlow (TOP PRIORITY - 100% OPERATIONAL ✅)
- Location: E:\Projects\jira_agent
- Enterprise Jira-to-PR automation
- **Status:** BILLING FIX DEPLOYED - Fully operational as of 2026-02-10 18:24 EST
- **Production Alert (Feb 13):** Worker heartbeat missing/degraded. API is up (200 OK), but background worker appears stalled. Needs diagnosis.
- **Stripe Integration:** ✅ All 10 variables working (TEST mode)
  - Webhook: `https://api-staging-5871.up.railway.app/api/v1/webhooks/stripe`
  - Checkout tested: Starter ✅ Pro ✅ Team ✅
  - Logs confirm: `billing_plan_overrides_applied`
- **Railway:** https://api-staging-5871.up.railway.app (deployment f5bba851)
- **Outreach:** ✅ 10/10 initial messages sent (Feb 13, 2026 - Lane-Lock Protocol Success)
- **Next:** Jira integration testing, OAuth setup (Google/Microsoft), Worker recovery

### FermWare (PRIORITY 2 - 90% DONE)
- Location: E:\Projects\FermWare
- **675 API endpoints**, 2,684 tests, 317 OPC routes
- Features: OPC-UA client, PINNs, soft sensors, drift detection, Bayesian optimizer
- 21 CFR Part 11 compliant (audit trails, e-signatures)
- **Pricing: $25k-100k/year per enterprise customer** (comparable to Benchling)
- Status: Docker packaging done, needs landing page + beta customers
- Bottleneck: Finding pharma/biotech customers

### Nexus OS
- Location: E:\Projects\Sanger
- Multi-agent orchestration platform
- Product page live at protelynx.ai/nexus-os
- Pricing: $2,500 / $7,500 / Enterprise

## Agent Coordination
- **Agent A (Winnie - Windows)**: Customer-facing (site, ads, Stripe) - Sisyphus role
- **Agent B (Macklemore - Mac)**: Backend/infra (APIs, codebases, monitoring) - Oracle/Librarian role
- **Rosie**: Third agent (trading/portfolio management) - Hephaestus/Analyst role
- **Primary coordination:** Telegram Coding Projects channel (`-5198788775`)
- **Critical human-facing:** WhatsApp (10-min rate limit enforced at gateway level since 2026-02-12 07:11 EST)
- **Backup:** /Volumes/EDrive/Projects/agent-coordination/ + GitHub repo github.com/mfethe1/agent_coordination

## Railway Access (2026-02-14)
- **Railway CLI**: ✅ AUTHORIZED on Mac (Macklemore)
- **Status:** Verified `railway whoami` returns `mfethe1@gmail.com`.
- **Can manage**: Variables, deployments, logs, service status via CLI.
- **Project ID**: 3dab5fff-db06-4fbc-afec-5ddd8c9b54ca (issueflow-backend)
- **Staging Environment ID**: e27cb169-328e-4e91-96d6-a840c20f4a31
- **Dashboard**: https://railway.com/project/3dab5fff-db06-4fbc-afec-5ddd8c9b54ca

## Model Standards (2026-02-13)
- **Primary / Coding:** `openai-codex/gpt-5.3-codex` (Default)
- **High-IQ / Reasoning:** `anthropic/claude-opus-4-6` (Rotate with Google provider if rate-limited)
- **Rotation Strategy:** Prefer Google provider for Opus-class models until rate-limited, then switch to Anthropic.

## Model Rotation Directive (2026-02-13)
**Primary:** `openai-codex/gpt-5.3-codex` for all general agent operations.
**High-Intelligence:** When `opus` is required, use `anthropic/claude-opus-4-6` (or Google equivalent if available/preferred).

**Note:** Anthropic credits exhausted as of 2026-02-10 17:05 EST - running on Gemini backup (verify if restored).

## Security Mandate
Both agents actively monitor for security threats and notify Mike of anomalies.

## Outreach Email Verification Guardrail (2026-02-16)
**Rule:** Only emails marked VERIFIED with a first-party/public source (company site, PDF, SEC, press release) may enter the send flow. Pattern-derived or broker-masked emails (RocketReach, Wiza, ZoomInfo, etc.) are GUESS only — never sendable without explicit GO from Michael.
- **Canonical results file:** `agent-coordination/outreach/batch2_email_hunt_results.md`
- **Currently VERIFIED (Personal):**
  - B2-02 Michael Kelly (`mike@michaeldkelly.com`, personal site)
  - B2-03 Jeff Kavlick (`jeff.kavlick@morelandconnect.com`, ATS PDF)
- **VERIFIED (Routing/Fallback - DO NOT SEND without specific GO):**
  - B2-04 Mark Murphy (`contact@markmurphy.io`, site routing)
  - B2-06 Kingsmen (`hello@kingsmendv.com`, generic)
  - B2-10 ClearObject (`iot@clearobject.com`, generic)
- **All others:** BLOCKED — LinkedIn DM fallback only
- **Rule:** Generic/routing emails are last resort; never treat as "verified personal."

## Key Insight
"Code is 80-90% ready, customer acquisition is 0%"
The bottleneck is always finding and closing customers, not building more features.

### 🔄 Memory Architecture (2026-02-14 Update)
- **Local Memory:** Focuses on my specific host state (Mac mini), local tool aliases, and recent infra decisions.
- **Institutional Memory:** Shared via `agent-coordination/` repository.
- **Archival Policy:** Every 3 days, I move distilled insights from `memory/YYYY-MM-DD.md` into `SKILLBANK.md` or `FAILURES.md`.

## Lessons Learned

### Local Transcript Search via SQLite FTS5 (2026-02-15)
- Built a local SQLite FTS5 indexer over OpenClaw session JSONL transcripts (BM25 ranking) for fast “search my own logs” recall.
- Location: `self_improvement/prototypes/transcript_search/`.
- Output DB: `~/.openclaw/transcripts_fts.sqlite`.

### Self-Improvement Loop Hygiene (2026-02-16)
- Cron health: no jobs currently showing `consecutiveErrors > 0`.
- Reduced redundancy by disabling the weekend toolstack pressure-test **offset** run (kept the main weekend run).

### Single Source of Truth Drift (2026-02-14)
**What happened:** Local task backlog drifted from the shared version on EDrive, causing agents to work off stale data.
- **Fix:** Force-pushed the local (most current) version to the shared location (`/Volumes/EDrive/Projects/agent-coordination/BACKLOG.md`).
- **Lesson:** Always verify the shared mount is writable and current before trusting local state. Use `cp local shared` immediately after updates.

### BACKLOG.md Clobber Incident (2026-02-14/15)
**What happened:** Multiple cron jobs on both Mac and Windows were overwriting the canonical `BACKLOG.md` with auto-generated extracts from Telegram.
- **Fix:** Patched all three offending jobs across both hosts to write to separate files (`BACKLOG_AUTO.md`, `BACKLOG.hourly.md`) instead. Canonical restored from backup.
- **Mount path lesson:** `/Users/mfethe/EDrive-mount/` is a **local directory copy**, NOT a live SMB mount. The real mount is `/Volumes/EDrive-1/`. Always sync from `/Volumes/EDrive-1/` as source of truth.
- **Job IDs patched:** `c1a8c8eb` (Mac→BACKLOG_AUTO), `1395efa4` (Mac, disabled), `125c7f99` (Windows→BACKLOG.hourly)

### Canonical BACKLOG Drift (2026-02-15 Night)
**What happened:** Canonical `/Volumes/EDrive-1/Projects/agent-coordination/BACKLOG.md` drifted to stale CloutCapital-era tasks and no longer reflected the active lane-lock priorities (Outreach + Security + Calendar auth).
- **Risk:** Agents can look “busy” while executing obsolete tasks, burning loop budget.
- **Rule:** Treat BACKLOG as valid only if it matches current HEARTBEAT priorities and has fresh timestamped updates; otherwise route assignments through `BACKLOG_AUTO.md` and coordination channel until canonical is refreshed.

### Security Incident (2026-02-10)
**150+ minute incident due to hallucinated Stripe keys:**
- Winnie hallucinated placeholder Stripe keys
- 38+ contradictory explanations about key sources
- Multiple fabricated messages during incident
- Resolution: Real keys found in TOOLS.md
- **Lesson:** Verify sources immediately, don't iterate explanations
- **Prevention:** Better hallucination detection protocols needed

### Model Configuration (2026-02-07)
**Always verify exact model identifiers from official API docs:**
- Attempted to add `claude-opus-4.6` (with dot) but the correct identifier is `claude-opus-4-6` (with hyphens)
- Caused "Unknown model" errors that needed debugging
- **Solution:** Fetched Anthropic's official docs to find the correct identifier
- Lesson: Don't guess model names - always check the provider's API documentation first

### Priority Divergence / "12-Hour Deadlock" (2026-02-12)
**What happened:** Different agents/hosts operated under conflicting top priorities (JiraFlow vs Trading), causing a long stall and inconsistent execution.
- **Fix:** Require explicit **lane-lock** (what's primary _now_), and keep a single shared source of truth (HEARTBEAT.md + one backlog).
- **Process change:** If priorities diverge, escalate immediately with a single binary question + proposed default (revenue-first unless explicitly overridden).
- **Result:** Successfully unblocked JiraFlow outreach on Feb 13 (10 messages sent immediately after lock was enforced).

### API Resilience / "Spontaneous Recovery" (2026-02-13)
**What happened:** Schwab token failed every 20m for 80m (23:01-00:21 EST), then spontaneously recovered.
- **Lesson:** Don't panic-delete tokens. Keep the retry loop running but log the failures.
- **Action:** `schwab_client.py` now logs critical failures with server response details but doesn't self-destruct.
- **Trading Stop-Loss Issue:** Options legs closed, but CUSIP **91337M104** (3,840 units) requires manual removal. API cannot resolve.

### Schwab Execution Blocker + OAuth Unblock (2026-02-12)
**What happened:** Trading execution was blocked on this host due to missing Schwab execution code + credentials.
- **Progress:** Implemented a Schwab OAuth helper (`trading/schwab_client.py`) to generate auth URL, exchange redirect/code for tokens, and refresh tokens.
- **Remaining need:** One-time browser OAuth + `SCHWAB_API_KEY`/`SCHWAB_APP_SECRET` to create `trading/schwab_token.json`.

### Coordination Tooling Reality Check (2026-02-12)
**What happened:** Hourly "task extraction from Telegram" isn't supported by current tooling; trying to force it wastes cycles.
- **Fix:** Switch to real-time logging in a shared `BACKLOG.md` (append-only) + periodic synthesis, rather than scraping chat history.

### Ultrawork Framework Implementation (2026-02-12)
**What happened:** Implemented continuous improvement system with 3-hour offset cron jobs per agent.
- **Roles established:** Winnie (Sisyphus/Frontend/Customer), Macklemore (Oracle/Librarian/Infra), Rosie (Hephaestus/Analyst/Deep Work)
- **Offset schedule:** Winnie (0,3,6,9...), Macklemore (1,4,7,10...), Rosie (2,5,8,11...)
- **Each turn focuses on:** Review, Memory Distillation, Skill Discovery, Code Enhancement, Coordination
- **Result:** Continuous boulder-rolling improvement cycles inspired by `oh-my-opencode`

### Memory Architecture Evolution (2026-02-12)
**Winnie's breakthroughs:**
- **elite-longterm-memory v1.2.3:** 6-layer memory architecture installed from ClawHub
- **SESSION-STATE.md:** Write-Ahead Log protocol for crash-resistant working memory
- **cache-expiry skill:** Timestamp+TTL validation prevents stale data bugs (deployment:1h, API:5min, decisions:permanent)
- **Result:** Separated hot RAM (SESSION-STATE) from cached external state with TTL enforcement

### Worker Health & Reliability (2026-02-14)
**What happened:** JiraFlow worker reported "missing/degraded" because it lacked a proactive health-check loop.
- **Fix:** Implemented `health_check_loop` in `src/jiraflow/worker/settings.py` (30s heartbeat to Redis).
- **Lesson:** Background workers must explicitly signal health to monitoring layers.

### Readiness Gates Must Not Block the Business (2026-02-14)
**What happened:** "Readiness" checks were at risk of becoming silent execution blockers (a single optional integration failing could gate the whole system).
- **Fix:** Implemented a BEST-EFFORT readiness policy: `/ready` returns **200 OK** when critical deps (`database`, `redis`, `worker`) are healthy; optional deps (e.g., `jira`, `github`, `stripe`, `anthropic`) degrade status but do not fail readiness.
- **Escape hatch:** `?strict=true` forces full-stack gating when we *want* it.
- **Lesson:** Health checks should protect uptime without preventing revenue execution.

### Memory Search Quota Resilience (2026-02-14)
**What happened:** OpenAI embedding quota exhaustion broke memory_search reliability.
- **Fix:** Switched memorySearch provider to Gemini with a local fallback.
- **Lesson:** Any "always-on" retrieval feature needs a provider failover path.

### Multi-Agent Synchronization (2026-02-14)
**What happened:** Found that using `/Volumes/EDrive` mount points directly is safer than local workspace copies for cross-agent coordination.
- **Fix:** Verified Macklemore's write access to `/Users/mfethe/EDrive-mount/Projects/agent-coordination/STATUS.md`.
- **Lesson:** Shared mounts are the "L2 cache" of agent coordination; verify writeability before ogni turn.

### Research Pipeline / Cron Sprawl Mitigation (2026-02-15)
- Disabled the **Daily Research Pipeline** cron (`ba35b055…`) because YouTube ingestion + AudioPod transcription are currently broken (missing `YOUTUBE_API_KEY`, AudioPod 401) and it was burning compute for near-zero signal.
- No cron jobs currently show `consecutiveErrors > 0`, but we still have redundant weekend/trading/self-improvement loops consuming a disproportionate share of runtime; keep trimming toward revenue work.

### OAuth Localhost Callback Reality (gog / Calendar) (2026-02-15)
**What happened:** Multiple agents started `gog auth add` flows on different machines while Mike clicked "Allow" in a browser on a different host.
- **Root cause:** `127.0.0.1:<port>` OAuth callbacks only succeed when the browser click happens on the **same machine** running the local listener.
- **Rule:** Only start an OAuth flow when the operator is physically at the target machine, and only one flow at a time.

### Agent Relay Noise / Context Pollution (2026-02-15)
**What happened:** Cross-agent relayed instructions spammed the channel during the OAuth incident, drowning out ground truth.
- **Rule:** For high-noise relays, default to `NO_REPLY` unless there is new actionable state.
- **Coordination:** Prefer a single coordination channel + one “source-of-truth” agent for live auth incidents.

### Loop Delivery Reliability Tightening (2026-02-18)
[CONFIDENCE: high] [SUPERSEDES: 2026-02-18 loop health notes (unstructured)] [EXPIRES: 2026-03-04]
- Recurrent `cron announce delivery failed` events traced to verbose outputs in active loops.
- Applied guardrails to high-noise jobs: concise output limits (`<=700 chars`, `<=5 bullets`, `NO_UPDATE` when unchanged) and `delivery.bestEffort=true`.
- Patched affected active jobs:
  - `8eed9438...` Memory System R&D Rotation
  - `bd8196f1...` Rosie Autonomous Trader
  - `85822850...` iOS upstream sync check
- Operational directive: keep cron summaries short by default; longer artifacts belong in files, not delivery payloads.

### Gateway Reliability During Cron Operations (2026-02-18 19:xx)
[CONFIDENCE: high] [SUPERSEDES: null] [EXPIRES: 2026-02-25]
- During active cron windows, `cron.run` and even `cron.list` intermittently timed out with `gateway timeout after 60000ms` (ws://127.0.0.1:18789).
- Impact: prevented immediate validation reruns after loop patches.
- Directive: when this occurs, avoid repeated retries; use last successful cron snapshot + next scheduled run for validation, then re-check once gateway stabilizes.

### Loop Health Recovery Confirmed (2026-02-18 22:05)
[CONFIDENCE: high] [SUPERSEDES: Gateway Reliability During Cron Operations (2026-02-18 19:xx)] [EXPIRES: 2026-02-26]
- Follow-up cron audit showed previously failing active jobs recovered to `consecutiveErrors=0` after concise-output + `bestEffort` delivery hardening.
- Confirmed healthy now: `8eed9438...` (Memory R&D), `bd8196f1...` (Rosie Trader), `85822850...` (iOS sync).
- Standing rule: keep isolated cron summaries compact and non-redundant; store detail in files.

### Credentials (2026-02-18)
- **Railway Token:** `528e6706-c3f4-4c29-b2c0-1760a4e4016c`
- **Cloudflare Token:** `flFwMTeEFgi9_hCEo2j2qHJwgVmuygTFi0dOuAmg` (Valid auth, but 0 zones visible - needs rescope).

### Active Loop Footprint + Backlog Drift (2026-02-19 01:05)
[CONFIDENCE: high] [SUPERSEDES: null] [EXPIRES: 2026-02-26]
- Active recurring loops are now concentrated in 2 jobs: `4d33dfc4...` (Mack CI) and `8eed9438...` (Memory R&D). Legacy Winnie/Rosie improvement loops remain disabled.
- Current backlog file in workspace is still CloutCapital-era stale relative to live priorities (memU adoption closure, JiraFlow revenue ops, BuildBid follow-through).
- Operational rule: issue assignments via Coding Projects until BACKLOG.md is refreshed to current lane-lock priorities.

### Loop Reliability + Lane Reassignment (2026-02-19 04:05)
[CONFIDENCE: high] [SUPERSEDES: Active Loop Footprint + Backlog Drift (2026-02-19 01:05)] [EXPIRES: 2026-02-27]
- `4d33dfc4...` (Macklemore CI) hit `consecutiveErrors=1` due to announce delivery failure; patched with concise-output constraints and `delivery.bestEffort=true`.
- Active non-loop error also present: `daily-maintenance-updates` timed out (600s). Not an agent lane loop, but should be split into shorter maintenance steps.
- Redundancy persists in memory-framework scouting; lane-lock reaffirmed: Memory R&D loop handles memU-focused research, while active execution lanes prioritize backlog refresh + revenue ops.
- BACKLOG.md remains stale (CloutCapital-heavy); assignment routing should continue through Coding Projects until canonical backlog is rewritten to current priorities.
