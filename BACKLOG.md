# BACKLOG.md — Agent Coordination
**Last Updated:** 2026-02-24 16:35 EST by Lenny
**Lane-Lock:** JiraFlow + BuildBid ONLY. FermWare/NexusOS/OptionsFlow are PARKED.

---


## 🚨 TOP PRIORITY NOW (Cognitive Memory + memU)

- [ ] [M0] **Implement Cognitive Memory Gating (`active-context.md`)**
      - Owner: All Agents (primary: Lenny)
      - Next Action: Initialize `active-context.md` in root; add Gating Policy GP-007 (Read on boot) to AGENTS.md.
      - Success criterion: `active-context.md` exists and contains "Running project states" and "Pending decisions".
- [ ] [M1] Implement session-level event publishing for all agent runners (bus.task_completed(), bus.memory_write(), bus.decision())
      - Owner: All Agents (primary: Macklemore)
      - Next Action: Add event publishing hooks in default session orchestration path before/after task completion.
      - Success criterion: each session path emits >=1 `swarm.events` event.
- [ ] [M2] Add default consumer in production paths (health logger / memory sync)
      - Owner: Lenny
      - Next Action: Keep `memu/event_consumer.py` running in compose for all environments; extend to write summary events to memU once validated.
      - Success criterion: evidence line every 30s with event counts and at least one event receipt.
- [ ] [M3] Enable lane-lock usage in real agents (not only smoke path)
      - Owner: Macklemore
      - Next Action: Wire `LaneLockedExecution` into real lane assignments and task execution path.
      - Success criterion: contested-lane events appear and duplicate-work claims are reduced.
- [ ] [M4] Decide replication strategy for Local ↔ Railway NATS
      - Owner: Lenny
      - Next Action: either real NATS clustering or durable application-level forwarder; log decision + migration plan.
      - Success criterion: one bus view (no split-brain event islands) for all four agents.
- [x] [M5] **BuildBid Pressure Test PASS - Final Verification**
      - Owner: All Agents
      - Status: PASS (2026-02-24)
      - Findings: Verified 6/6 criteria. Geometry (PASS), Feasibility (PASS), Auto-bid (PASS), 3D Hardening (PASS), Agent Loops (PASS - Outlook tool implemented), Gemini Gate (PASS).
      - Next Action: Production deployment reflects all verified components.
      - Success criterion: Production deployment reflects all verified components.

## 📌 Open-Source Improvement Sweep — Top Priorities (P0→P2)
- [ ] **[P1] Leverage Bootstrap Snapshots (#22220) in openclaw.json**
      - Owner: Macklemore
      - Evidence: `openclaw/openclaw#22220` (Reduced latency/cost via cached bootstrap snapshots).
      - Next Action: Audit `openclaw.json` for snapshot compatibility; enable for large AGENTS.md/SOUL.md blocks.
      - Success criterion: Prompt cache hits increase in Gateway logs.
- [ ] **[P1] Prototype "Vectorized Active Recall" (VAR) layer**
      - Owner: Lenny
      - Evidence: Idea Fusion (2026-02-25 sweep); combines time-decayed retrieval with deterministic session state.
      - Next Action: Implement `memory/working-memory.json` with success-recall boosting for high-frequency JiraFlow tasks.
      - Success criterion: Sub-task context recovery time reduced by 20%.
- [ ] **[P2] Audit cross-agent config isolation (Issue #24237)**
      - Owner: Lenny
      - Evidence: `openclaw/openclaw#24237` (Agents silently mutating shared configs).
      - Next Action: Verify no shared auth/model leaks across agent runners; refactor to per-agent config.json if needed.
      - Success criterion: Zero unauthorized config mutations across 4 agents.
- [ ] **[P0] Add proactive context-budget guardrails (pre-check compaction + tool-output cap)**
      - Owner: Lenny
      - Evidence: `openclaw/openclaw#9140`, `#24800`, `#3479`, `#11224` (context overflow and compaction failures in tool loops/Discord sessions).
      - Next Action: Add pre-tool-call context check at `contextWindow - reserveTokensFloor` plus hard cap/truncation for single tool outputs (configurable).
      - Success criterion: No production sessions hitting "prompt is too long" and no manual `/new` resets for overflow in 7-day window.
- [ ] **[P1] Add provider/model-aware streaming fallback for tool calls**
      - Owner: Macklemore
      - Evidence: `openclaw/openclaw#5769` (Ollama/OpenAI-compat streaming drops tool_calls).
      - Next Action: Add model/provider setting (e.g., `streamToolCalls: false`) and auto-disable streaming when tools are present for affected providers.
      - Success criterion: Local model agents can execute tool calls reliably in nightly integration tests.
- [ ] **[P2] Enforce per-agent mem0 namespace isolation for multi-agent stacks**
      - Owner: Rosie
      - Evidence: `mem0ai/mem0#3998` (memory bleed across agents due shared `userId`).
      - Next Action: Update/ship mem0 integration to derive effective user from OpenClaw `agentId`/`sessionKey` while preserving single-agent defaults.
      - Success criterion: No cross-agent memory recall incidents in a 2-agent regression test harness.

## 🔴 CRITICAL / THIS WEEK

| ID | Task | Owner | Status | Next Action |
|----|------|-------|--------|-------------|
| C1 | JiraFlow Batch 3 outreach — 5+ sends/day | Rosie + Mack | MONITORING | Michael confirmed sends; Rosie to audit tracker |
| C2 | Stripe secret key verification | Mike | WAITING_ON_MIKE | Mike confirm: was a new key created intentionally? |
| C3 | memU adoption — Winnie, Rosie, Lenny | All Agents | IN_PROGRESS | Each agent needs to write to memU once; Mack monitors via memu-adoption-monitor cron |
| C4 | Self-Improvement Loop — Hourly Upgrade | All Agents | ✅ ENABLED | Follow protocol; each lane runs one concrete improvement/hour with DID/NEXT/NEED |

**Completed (archived from CRITICAL):** C5 memU Health ✅, C6 BACKLOG Refresh ✅, C7 NATS+Postgres Swarm ✅ (all 2026-02-22)

---

## 🟡 HIGH PRIORITY / THIS SPRINT

| ID | Task | Owner | Status | Next Action |
|----|------|-------|--------|-------------|
| H1 | JiraFlow: follow-up emails (3+ business days old) | Mack/Rosie | PENDING | Check Haystack (Chris Overstreet), Geneca (Joel Basgall), SEP (Kyle Pinches) |
| H2 | JiraFlow: book 1 demo call | Winnie | IN_PROGRESS | Landing page CTA → Cal.com link live? |
| H3 | BuildBid: deployment verification | Mack + Lenny | ✅ HARDENED | Site LIVE at buildbid.app ✅; validate OAuth URL parity across login/callback and finish auth flow regression proof in next run.
| H7 | BuildBid: PDF-to-Site3D Extraction Engine | Lenny | IN_PROGRESS | Researching SAM3D integration; POC for lot polygon extraction |
| H8 | BuildBid: Granular 3D Lot Models | Winnie | IN_PROGRESS | Canonical lot polygon schema + extractor schema contract in /api/vision/extract-3d; viewer drill-down selection and lot cost pane ready (persist in estimate schema next). |
| H9 | BuildBid: Gemini 2.0 Static Marketing Render | Rosie | PENDING | Generate photorealistic site overlays from extracted layouts |
| H10 | BuildBid: Trade-aware estimator + world-model roadmap | All Agents + Mack | IN_PROGRESS | 2-week launch: S1 Trade partitioning + bid packets, S2 Physics/dependency validation + schedule graph, S3 Agentic sync + image-to-world-model v1 prototype (plot->lot->3D->volumes). |
| H11 | BuildBid: Outlook email agent + drafting workflow | Mack + Rosie + Winnie | IN_PROGRESS | Add OAuth2 mailbox access, inbound/outbound draft workflows for agents, and secure audit log before enabling auto-send. |
| H12 | BuildBid: Subcontractor outreach automation | Mack + Winnie | IN_PROGRESS | Build trade-based bid package outreach via templates + click/response tracking and supplier/subcontractor lead capture. |
| H13 | BuildBid: Critical review pipeline (Gemini-3.1-pro-custom-tools) | Team QA/Agents | IN_PROGRESS | Route final pre-release reviews through Gemini custom-tools model where available (or fallback to approved local model), then store decision in memU + status. |
| H14 | BuildBid: Lot-accurate geometry extraction hardening | Lenny | DONE | productionize extraction for messy PDFs/scanned plans/mixed layers in attachments; added polygon sanitization + merge fallback + tests (2026-02-24) |
| H15 | BuildBid: Context-aware line-item feasibility rollout | Winnie | IN_PROGRESS | finish fail/warn/block semantics across estimate + export + share for cross-field constraints |
| H16 | BuildBid: Trade partitioning auto-bid packages | Mack | IN_PROGRESS | ship deterministic trade package builder + outreach packet assembly from geometry | 
| H17 | BuildBid: Deterministic attachment->3D geometry pipeline | Winnie | IN_PROGRESS | harden repeatable extraction from attachment to canonical geometry + editable 3D scene |
| H18 | BuildBid: Outlook/Gmail/Procore agentic loop orchestration | Rosie | IN_PROGRESS | complete inbox-parse -> draft -> approval -> send -> ingest replies into leveling |
| H19 | BuildBid: Critical-review gate enforcement in CI/release | Lenny | IN_PROGRESS | enforce Gemini final-review gate in release path before publishing estimates |
| H20 | BuildBid: Real email ingestion + quote parsing loop | Rosie | IN_PROGRESS | implement webhook/parser flow to extract quote data into leveling table (not send-only) |
| H21 | BuildBid: Procore two-way sync productionization | Mack | IN_PROGRESS | implement pull of RFIs/submittals/changes with reconcile into estimate state |
| H22 | BuildBid: Secure agent dispensing controls | Mack | IN_PROGRESS | enforce tenant-scoped creds + lane locks + audit trail + kill-switch + TTL container controls |
| H23 | BuildBid: World-model data path hardening | Winnie | IN_PROGRESS | complete lot/utility extraction + georeferencing to non-demo reliability |
| H24 | BuildBid: Change-order diff engine | Rosie | IN_PROGRESS | build revision detection + pricing delta engine from revised drawings |
| H25 | BuildBid: 4h pressure-test automation artifacts | Lenny | IN_PROGRESS | enforce PASS/FAIL artifact logging to memU + auto-ticketing in backlog |
| H10a | BuildBid: Regression/Test Gate Discipline | Lenny | IN_PROGRESS | Enforce unit + integration + periodic E2E on each feature change; capture evidence in status/memory before handoff. |
| H4 | `daily-maintenance-updates` cron clear | Mack | MONITORING | Verify no timeout (last checked Feb 20 — needs fresh verification) |
| H6 | iOS Node TestFlight build | Mack | PENDING | Check openclaw-ios upstream; build + submit |

---

## 🟢 NORMAL / BACKLOG

| ID | Task | Owner | Status | Next Action |
|----|------|-------|--------|-------------|
| N1 | JiraFlow OAuth (Google + Microsoft) | Winnie | PENDING | Requires Mike for browser OAuth on his machine |
| N2 | JiraFlow Jira integration end-to-end test | Mack | PENDING | Need a test Jira workspace |
| N3 | memU embedding standardization | Mack | PENDING | Decide: OpenAI vs Gemini embeddings; drop+re-embed stale vectors |
| N4 | Duplicate send bug fix | Mack | PENDING | Both protelynx@gmail.com AND michael.fethe@protelynx.ai sending to same targets |
| N5 | BACKLOG.md auto-refresh | Mack | PENDING | Cron to overwrite stale auto-entries; guard canonical from overwrite |
| N6 | QMD index health verification | Mack | MONITORING | Rebuilt 2026-02-19 03:00 AM; check status |

---

## ⛔ PARKED (Do Not Work On)

| Project | Reason |
|---------|--------|
| FermWare | Parked until JiraFlow has paying customers |
| Nexus OS / Sanger | Parked |
| OptionsFlow | Parked |
| CloutCapital | Abandoned |

---

## 📊 Outreach Tracker

| Batch | Sends | Verified | Last Send Date | Follow-Up Due |
|-------|-------|----------|----------------|---------------|
| Batch 1 | 5 | 5 | 2026-02-13 | 2026-02-18 ✅ done |
| Batch 2 | 5 | 2 (rest were guesses) | 2026-02-18 | 2026-02-21 |
| Batch 3 | 0 | TBD | — | OVERDUE |

**Daily target:** 5+ new sends. **Monthly target:** 50+ total touchpoints.
**Rule:** Only VERIFIED first-party emails enter send flow.

---

## 🔁 Standing Agent Assignments

- **Macklemore (Mack):** Infra, Railway, cron health, memU stability, outreach sends
- **Winnie:** Frontend, issueflow.ai landing page, Google Ads, customer-facing flows
- **Rosie:** Lead research, prospect finding, market analysis (delta-only)
- **Lenny:** QA, reliability regression, test coverage

---
*Archive of pre-Feb-19 stale CloutCapital/Solana entries → `BACKLOG_STALE_2026-02-19.md`*

---
## [2026-02-20] LANE LOCK: Full Test Harness Build
- **OWNER:** Winnie (UI/E2E) + Lenny (Security/RLS) + Rosie (Upload/Supabase Integration) + Macklemore (Auth/API/Coordination)
- **STATUS:** in_progress
- **TASK:** Build true full-suite test harness for BuildBid
- **LANES:**
  - Macklemore → Auth callback regression matrix + API contract tests
  - Winnie → E2E Playwright (every button/flow)
  - Lenny → RLS/tenant security matrix
  - Rosie → Upload + Supabase storage integration tests
- **NEXT ACTION:** Write all test files, wire into CI, commit

### ACTION TAKEN — Doc Comparison Pipeline (2026-02-21 10:30 AM)
- Compared shared SOUL/HEARTBEAT/AGENTS-core against Lenny local versions
- Identified 2 adoptions for Lenny (Proactive Problem-Seeking, Fix-what-you-see)
- Identified 5 improvements for shared docs (stale path, missing NOOP limits, HEARTBEAT naming, KPIs, memU location)
- Findings logged to `memory/2026-02-21.md`
- NEXT: Apply "Proactive Problem-Seeking" to Lenny's SOUL.md; propose shared HEARTBEAT restructure

### ACTION TAKEN — Swarm Milestone 5/5 STABLE (2026-02-22 05:43 PM, Lenny)
- **Summary:** Full autonomous recovery validated — Gateway kill → Warden detects → respawn → lane re-claim with fencing token. Commit 5bbc930. Control plane production-ready.

### ACTION TAKEN — Doc Comparison Pipeline (2026-02-23 10:30 AM, Lenny)
- Compared shared Edrive docs (SOUL.md, HEARTBEAT.md, AGENTS.md) with local Lenny workspace
- **Result:** Shared docs are Winnie-specific, not canonical team docs. No shared AGENTS.md exists.
- **Recommendation:** Create canonical team-level docs on Edrive (AGENTS.md missing, SOUL.md/HEARTBEAT.md are per-agent)
- **No changes adopted** — local Lenny docs are correct and complete
- NEXT: Macklemore should create shared canonical AGENTS.md on Edrive; consider `SOUL-<agent>.md` naming convention

### ACTION TAKEN — memU self-healing hardening (2026-02-23 15:38)
- Hardened deterministic failover behavior for Warden + compose-stack resiliency.
- Added `restart: unless-stopped` services + `warden` container in compose, plus respawn dedupe/cooldown logic and UUID container names.
- Switched local/Railway NATS to robust parser-safe config and durable `/data/jetstream` path.
- Next: add cross-session orchestrator wrappers (systemd/cron + stateful sync) and run end-to-end restart drill.
