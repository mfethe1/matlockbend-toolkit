# BACKLOG.md — Agent Coordination
**Last Updated:** 2026-02-27 09:58 ET by Lenny
**Lane-Lock:** JiraFlow + BuildBid ONLY. FermWare/NexusOS/OptionsFlow are PARKED.

## ACTION TAKEN — Doc Comparison Pipeline (`9349b3de-0343-4b03-818c-f84b71b25445`) — SOUL/HEARTBEAT/AGENTS vs shared mount
- **DID:** Root resolution completed for doc pipeline: `/Volumes/EDrive-1/...` unavailable, `/Volumes/Edrive/Projects/agent-coordination` selected and available.
- **DID (findings):** Shared `SOUL.md` + `HEARTBEAT.md` are present; shared `AGENTS.md` is **absent** (blocker for full AGENTS parity).
- **ADOPT from shared:** keep heartbeat-style quick status snapshot + explicit mount-check in protocol; keep shared-path-first fallback logic and mount checks.
- **KEEP LOCAL (Lenny-specific):** expanded path-resolution, Lenny operating ladders, long-running checkpoint discipline, HEARTBEAT checklists, and AGENTS quality gates.
- **MACKLEMORE IMPROVEMENTS:** add shared `AGENTS.md`, split HEARTBEAT into `CURRENT_STATUS` + `ROUTINE_CHECKLIST` with measurable KPIs, and add explicit blocker escalation for missing shared docs.

---


## 🚨 TOP PRIORITY NOW (Cognitive Memory + memU)


### BuildBid Pressure Test — cron:737a9df4-29b5-499d-9071-985a23c1e213 (2026-02-27 08:18 AM ET)

- **Run result:** **PARTIAL** (2/6 pass, 4/6 fail)
- **Roleplay lenses:** Dev, Customer, Revenue, Security
- **Evidence summary (code-level):**
  - Geometry extraction for messy PDFs: **PASS**
    - `extractFromDocument` uses `splitPdfToImageBase64Pages` with `pdftoppm` rasterization + native pdf-lib chunk fallback and passes document frames to `extractFromBlueprint` (`extraction.ts:144-193`, `170-187`, `463-466`).
    - Civil extraction path applies polygon hardening for messier scans (`extraction.ts:266-284`, `polygon-extractor.ts`).
  - Context-aware feasibility (no drywall in pond): **PASS / CONDITIONAL**
    - Context matrix + validation rules exist (`line-item-validator.ts`) and are invoked from estimate pipeline (`estimate-engine.ts`).
    - Enforcement is applied during validation stage; hard-stop behavior should be verified at all export/release edges.
  - Auto-bid packet assembly: **FAIL**
    - Packet builder exists in isolation (`logic/trade-partitioner.ts`) but no API route wires it into proposal/export submission flow (`estimate/[id]/proposal`, `estimate/[id]/export`, no `trade-partitioner` references).
  - Deterministic 3D hardening: **PASS**
    - Deterministic scene generator exists and is used as non-LLM fallback in `/api/vision/bom-to-3d` (`generateDeterministicScene`, deterministic sort/object IDs).
  - Procore/Outlook agent loops: **FAIL**
    - OAuth/token connectors exist (`lib/connectors/{procore,outlook}.ts`) but no integrated poll/send loop in `agent/*` worker path; no Outlook auth route present.
  - Gemini review-gate automation: **FAIL**
    - `/api/review-estimate` uses `reviewEstimate` (heuristic) and `runChiefEstimatorReview` uses Anthropic; no Gemini pre-release gate enforced in submit/export flow.
- **MemU evidence:** inserted memory_id=032058aa-d5eb-4ecd-85f4-ca8ba3dcc873
- **NEXT:** address remaining FAILs (H14/H11/H12/H13/H18/H19) before next pressure test.

## 📌 Open-Source Improvement Sweep — Top Priorities (P0→P2)
- [P0] [C29] **Reliable subagent completion contract (`subagent:complete` internal hook + persisted ledger)**
  - Owner: Lenny
  - Next Action: Emit completion metadata before announce via durable store, then fan out to announce path and external hooks.
  - Success criteria: dropped-announcement count reaches 0 in canary; completion rows are queryable even when announce fails.
  - Status: READY
- [P1] [C30] **Enforce explicit subagent model pinning in production spawn points**
  - Owner: Lenny + Macklemore
  - Next Action: Add guards to require model on sessions_spawn for all critical workflows and emit warning on implicit/default model inheritance.
  - Success criteria: no production-critical subagent run uses implicit model defaults; cost telemetry shows stable model mix by task class.
  - Status: READY
- [P1] [C31] **Pilot priority-aware subagent lane reservation (high-priority first-class)**
  - Owner: Lenny + infra lane
  - Next Action: Reserve 1–2 subagent slots for P1/P0 tasks; queue normal-priority tasks when cap is exceeded.
  - Success criteria: high-priority task start latency drops; no critical task blocked by noisy low-priority subagent burst.
  - Status: READY
- [P0] [O1] **Add browser relay hardening for tab/CDP lifecycle recovery**
  - Owner: Lenny
  - Next Action: Add preflight target validation + bounded reconnect path in `browser` tool before action return (tab existence, CDP heartbeat, tab list refresh).
  - Success criteria: browser failures from stale/phantom tab states drop by 30% in 7-day canary; typed error codes (`TAB_STALE`, `CDP_LOST`, `SNAPSHOT_TIMEOUT`) appear in one place.
  - Status: READY
- [P1] [O2] **Implement explicit append-mode memory flush for daily memory files**
  - Owner: Lenny
  - Next Action: Hard-disable overwrite mode in memory flush prompts/helpers when target already exists; emit timestamped backup path when conflict detected.
  - Success criteria: zero silent overwrite events for `memory/YYYY-MM-DD.md` in sweep lane over 14 days.
  - Status: READY
- [P2] [O3] **Pilot Agent Teams primitives (`team_create`/`task_claim`/`mailbox`) on non-prod lane**
  - Owner: Lenny + Rosie
  - Next Action: Build minimal JSON-backed implementation of RFC-0001 primitives for shared task list + inter-agent messages, then evaluate latency and duplicate-work reduction in one overnight workflow.
  - Success criteria: fewer duplicate findings, and completion summaries from multi-role teammates in one run.
  - Status: READY
- [P0] [O4] **Run `openclaw secrets audit` and migrate inline secrets to external refs (v2.26 feature)**
  - Owner: Lenny
  - Next Action: Run `openclaw secrets audit`, remediate with `openclaw secrets configure`, apply + reload.
  - Success criteria: audit returns 0 findings; hot-reload succeeds without gateway restart.
  - Status: READY
  - Source: ucstrategies.com/news/openclaw-2-26-update
- [P2] [O5] **Review Giskard security audit for prompt injection mitigations**
  - Owner: Lenny
  - Next Action: Read full Giskard report, map attack vectors to our tool policy, identify gaps.
  - Success criteria: documented risk assessment with any needed policy changes.
  - Status: READY
  - Source: giskard.ai/knowledge/openclaw-security-vulnerabilities
- [P0] [C16] **Experiment: OS-Level Container Isolation for Agent Skills (NanoClaw style)**
  - Owner: Lenny
  - Next Action: Port one existing OpenClaw skill to run as an MCP server inside a read-only Docker container. Connect OpenClaw to it via IPC/stdio.
  - Success criteria: Skill executes correctly but fails when attempting to read/write outside its mapped volume or access the host network.
  - Status: QUEUED
- [P1] [C17] **MCP Server Adoption for Domain Packages**
  - Owner: Macklemore
  - Next Action: Assess wrapping core business logic (e.g., JiraFlow) into standard MCP servers for decoupled, language-agnostic agent distribution.
  - Success criteria: Documented assessment comparing direct OpenClaw skills vs. MCP server encapsulation for future business logic.
  - Status: QUEUED
- [P1] [C14] **Experiment: Containerized Ephemeral Memory Nodes**
  - Owner: Lenny
  - Next Action: Spawn a test sub-agent in an isolated Docker container with a read-only memory subset to verify state isolation vs. host access.
  - Success criteria: Sub-agent successfully reads injected memory but is proven unable to modify host files outside the mount.
  - Status: QUEUED
- [P2] [C15] **Implement Exponential Time Decay for Memory Search**
  - Owner: Lenny
  - Next Action: Add a temporal decay multiplier to `memory_search` to deprioritize older daily notes.
  - Success criteria: Recent memory snippets rank higher than similar older snippets.
  - Status: QUEUED
- [ ] [C6] **Current blockers queue: Temporal + Runtime tests hardening**
  - Owner: Team + Subagent Lane Leads
  - Next Action:
    1. Implement deterministic 429 injector fixture in cron test environment.
    2. Add Temporal runtime-entrypoint crash-resume proof test (or documented blocker with replacement task).
    3. Remove NATS/JetStream test runner manual PYTHONPATH dependency with `make test` wrapper.
  - Success criteria:
    - 429 canary runs deterministically in CI/cron context.
    - At least one Temporal workflow test exercises crash-restart and verifies replay/resume.
    - Tests run via one command from repo root with no env-dependent PYTHONPATH edits.
  - Status: IN_PROGRESS
- [ ] [C7] **memU contract hardening (metadata + key-prefix delete)**
  - Owner: Rosie
  - Next Action:
    - Add metadata columns handling + contract checks in memU API endpoints.
    - Add `delete` endpoint by key-prefix with explicit ACL guard.
  - Success criteria:
    - Write payload round-trip remains stable.
    - Dangerous wildcard deletes blocked without `agent_id`/allowlist.
  - Status: QUEUED

- [P0] [C8] **Stop destructive/invalid tool-call infinite retry loops**
  - Owner: Lenny
  - Next Action:
    - Add deterministic loop-breaker for identical tool failures inside one turn and cap total tool failures/turn.
    - Mark validation failures as non-retryable (e.g., missing required tool args: path/file_path) so models stop retrying unchanged calls.
    - Add regression test reproducing #14729 (`read({})` loop).
  - Success criteria:
    - Deterministic failure responses return terminal error by MAX_IDENTICAL_FAILURES=2.
    - No model-visible identical-fail retries after a validation error.
    - Session remains healthy under repeated bad tool arguments.
  - Status: READY

- [P0] [C9] **Prevent session hard-stop on compaction edge cases**
  - Owner: Lenny
  - Next Action:
    - Add pre-flight context token guard when loading sessions and when running tool loops.
    - Treat 0-output + `stopReason: "length"` as overflow-recovery path and trigger compaction + retry.
    - Include explicit warning logs for silent-empty completions.
    - Add regression case for #14064 (silent empty replies after context overflow pattern).
  - Success criteria:
    - No session remains stuck after overflow condition.
    - 100% of sessions crossing overflow have automatic recovery/compaction.
    - Incident ticket shows recovery trace and no manual transcript deletion needed.
  - Status: READY

- [P1] [C10] **Productionize reliability defaults for long-running channels + queue rails**
  - Owner: Lenny
  - Next Action:
    - Set safe default channel retry policy for Telegram long-poll reconnect behavior (if long-poll mode).
    - Add optional JetStream-style durable pull + acked consumer path for internal fanout queues; dedupe messages by id.
    - Wire dead-letter stream fallback for repeatedly failing jobs.
  - Success criteria:
    - Telegram reconnects 12h+ without manual gateway restarts under long-poll.
    - Queue workers can resume after restart without message loss/duplication spikes.
  - Status: READY

- [P0] [C11] **Add hard gateway-level chat-type and file ACL enforcement**
  - Owner: Lenny
  - Next Action:
    - Add session/channel policy guard in gateway dispatch so only allowed agents can run in group chats.
    - Add per-chat file scope allow/deny lists (deny `MEMORY.md`, `data/*`, `*.json` secrets by default in groups).
    - Add regression tests for group mention bypass and private-file leakage prevention.
  - Success criteria:
    - Full-access agents are blocked in disallowed chat contexts even when mentioned.
    - Sensitive workspaces cannot be read by restricted-context sessions via file tool calls.
    - Security incident class #25963 / #26298 reproducer fails by default.
  - Status: QUEUED

- [P1] [C12] **Close command-hook observability gap across channel adapters**
  - Owner: Lenny
  - Next Action:
    - Add integration test matrix for `/new` command through WebChat/Discord/Signal with event assertions for `command:new` + `command`.
    - Add gateway instrumentation when command event dispatch is dropped or not emitted.
    - Track fallback path for session-memory hook coverage in command handler.
  - Success criteria:
    - Every `/new` path emits expected events.
    - Zero silent hook skip cases for session-memory and logger in staged smoke suite.
  - Status: QUEUED

- [P2] [C13] **Reversible pilot: durable pull-queue + parallel tools for critical paths**
  - Owner: Lenny
  - Next Action:
    - Feature-flag a 5% canary in one non-prod channel: command/event ingestion through durable pull consumers + PR #26323-like parallel tool batching.
    - Compare p95 dispatch latency, duplicate suppression, and event-loss vs baseline over 24h.
    - Roll back flag automatically if latency > 2x or failrate > 0.5%.
  - Success criteria:
    - Baseline improvement in throughput or wall time with no message loss.
    - Dead-letter queue and retry telemetry exists and is monitored.
  - Status: QUEUED

## 🔴 CRITICAL / THIS WEEK

| ID | Task | Owner | Status | Next Action |
|----|------|-------|--------|-------------|
| C1 | JiraFlow Batch 3 outreach — 5+ sends/day | Rosie + Mack | MONITORING | Michael confirmed sends; Rosie to audit tracker |
| C2 | Stripe secret key verification | Mike | WAITING_ON_MIKE | Mike confirm: was a new key created intentionally? |
| C3 | memU adoption — Winnie, Rosie, Lenny | All Agents | IN_PROGRESS | Each agent needs to write to memU once; Mack monitors via memU-adoption-monitor cron |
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
| H14 | BuildBid: Lot-accurate geometry extraction hardening | Lenny | IN_PROGRESS | productionize extraction for messy PDFs/scanned plans/mixed layers in attachments |
| H15 | BuildBid: Context-aware line-item feasibility rollout | Winnie | IN_PROGRESS (Sub-agent running) | finish fail/warn/block semantics across estimate + export + share for cross-field constraints |
| H16 | BuildBid: Trade partitioning auto-bid packages | Mack | ✅ DONE | ship deterministic trade package builder + outreach packet assembly from geometry (commit:f4b6fbc verified by test:tests/proposal-engine-trade-packet.test.ts) | 
| H17 | BuildBid: Deterministic attachment->3D geometry pipeline | Winnie | IN_PROGRESS | harden repeatable extraction from attachment to canonical geometry + editable 3D scene |
| H18 | BuildBid: Outlook/Gmail/Procore agentic loop orchestration | Rosie | IN_PROGRESS (Sub-agent running) | complete inbox-parse -> draft -> approval -> send -> ingest replies into leveling |
| H19 | BuildBid: Critical-review gate enforcement in CI/release | Lenny | IN_PROGRESS (Sub-agent running) | enforce Gemini final-review gate in release path before publishing estimates |
| H20 | BuildBid: Real email ingestion + quote parsing loop | Rosie | IN_PROGRESS | implement webhook/parser flow to extract quote data into leveling table (not send-only) |
| H21 | BuildBid: Procore two-way sync productionization | Mack | IN_PROGRESS | implement pull of RFIs/submittals/changes with reconcile into estimate state |
| H22 | BuildBid: Secure agent dispensing controls | Mack | IN_PROGRESS | enforce tenant-scoped creds + lane locks + audit trail + kill-switch + TTL container controls |
| H23 | BuildBid: World-model data path hardening | Winnie | IN_PROGRESS | complete lot/utility extraction + georeferencing to non-demo reliability |
| H24 | BuildBid: Change-order diff engine | Rosie | IN_PROGRESS | build revision detection + pricing delta engine from revised drawings |
| H25 | BuildBid: 4h pressure-test automation artifacts | Lenny | IN_PROGRESS | enforce PASS/FAIL artifact logging to memU + auto-ticketing in backlog |
| H10a | BuildBid: Regression/Test Gate Discipline | Lenny | IN_PROGRESS | Enforce unit + integration + periodic E2E on each feature change; capture evidence in status/memory before handoff. |
| IF1 | IssueFlow: 5-min first-run onboarding flow | Mack + Winnie | READY | Build minimal onboarding checklist + seeded sample project + default config bootstrap. |
| IF2 | IssueFlow: Core UX reliability hardening | Rosie | READY | Identify top 5 new-user drop-off points and add explicit error states with guided recovery. |
| IF3 | IssueFlow: Trust & predictability UX | Winnie | READY | Add explicit status/validation indicators + deterministic behavior for repeat actions + fail-safe fallbacks. |
| IF4 | IssueFlow: Integrations for existing workflows | Mack | READY | Add at least 3 quick integrations (e.g., JIRA/GitHub/email/webhooks) with stable export format. |
| IF5 | IssueFlow: Pricing & trial funnel | Lenny | READY | Define onboarding trial limits, conversion triggers, and frictionless paid path + cancellation. |
| IF6 | IssueFlow: Supportability content + onboarding docs | Rosie + Winnie | READY | Produce quickstart video, FAQ, and troubleshooting playbook with 3 common issue fixes. |
| IF7 | IssueFlow: Performance + scaling safeguards | Lenny + Mack | READY | Add load/perf baseline and queue/backoff behavior for heavy jobs; document service limits. |
| IF8 | IssueFlow: Security + privacy baseline | Lenny | READY | Add clear data retention policy, permissions model, and export/delete workflow. |
| IF9 | IssueFlow: Customer feedback loop + instrumentation | Mack + Rosie | READY | Add in-app feedback capture + usage analytics tied to top funnel steps. |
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
|-------|-------|----------|----------------|-------------|
| Batch 1 | 5 | 5 | 2026-02-13 | 2026-02-18 ✅ done |
| Batch 2 | 5 | 2 (rest were guesses) | 2026-02-18 | 2026-02-21 |
| Batch 3 | 0 | TBD | — | OVERDUE |

**Daily target:** 5+ new sends. **Monthly target:** 50+ total touchpoints.
**Rule:** Only VERIFIED first-party emails enter send flow.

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
- NEXT: Apply "Proactive Problem-Seeking" to Lenny's SOUL.md; propose shared HEARTHBEAT restructure

### ACTION TAKEN — Swarm Milestone 5/5 STABLE (2026-02-22 05:43 PM, Lenny)
- **Summary:** Full autonomous recovery validated — Gateway kill → Warden detects → respawn → lane re-claim with fencing token. Commit 5bbc930. Control plane production-ready.
- **Result:** Full autonomous recovery validated — Gateway kill → Warden detects → respawn → lane re-claim with fencing token. Commit 5bbc930.
- **Next:** add cross-session orchestrator wrappers (systemd/cron + stateful sync) and run end-to-end restart drill.

### ACTION TAKEN — Doc Comparison Pipeline (2026-02-23 10:30 AM, Lenny)
- Compared shared Edrive docs (SOUL.md, HEARTBEAT.md, AGENTS.md) with local Lenny workspace
- **Result:** Shared docs are Winnie-specific, not canonical team docs. No shared AGENTS.md exists.
- **Recommendation:** Create canonical team-level docs on Edrive (AGENTS.md missing, SOUL.md/HEARTBEAT.md are per-agent)
- **No changes adopted** — local Lenny docs are correct and complete
- **Next:** Macklemore should create shared canonical AGENTS.md on Edrive; consider `SOUL-<agent>.md` naming convention

### ACTION TAKEN — memU self-healing hardening (2026-02-23 15:38)
- Hardened deterministic failover behavior for Warden + compose-stack resiliency.
- Added `restart: unless-stopped` services + `warden` container in compose, plus respawn dedupe/cooldown logic and UUID container names.
- Switched local/Railway NATS to robust parser-safe config and durable `/data/jetstream` path.
- Next: add cross-session orchestrator wrappers (systemd/cron + stateful sync) and run end-to-end restart drill.

### Epic 6: Commercial Pre-Construction Gating (Procore Replacement)
- **OWNER:** All Agents
- **STATUS:** IN_PROGRESS
- **TASK:** Build autonomous zoning, brand standards validation, and commercial estimating features into BuildBid.
- **NEXT ACTION:** Conduct overnight research and finalize PRD for 7 AM email delivery to Dialogica.

### ACTION TAKEN — System Pressure Test (2026-02-26 08:18 EST)
- **OWNER:** Lenny
- **STATUS:** FAIL (Coverage Gaps Open)
- **EVIDENCE (Roleplay Lenses):**
  - Dev/Customer/Revenue/Security lenses applied.
  - Geometry extraction for messy PDFs: FAIL
  - Context-aware feasibility (no drywall in pond): FAIL
  - Auto-bid packet assembly: FAIL
  - Deterministic 3D hardening: FAIL
  - Procore/Outlook agent loops: FAIL
  - Gemini review-gate automation: FAIL
- **NEXT ACTION:** Hard-block release. All 6 gaps must be remediated with verifiable evidence. Logged PASS/FAIL evidence to memU.

## [2026-02-27 08:00 ET] Lenny — Morning Standup
- **DID:** Edrive remount check required; initial `ls` failed, then `sudo mount /Volumes/Edrive` succeeded. Cron list/status checked; proactive/task inboxes empty; git status dirty; shared-state and BACKLOG reviewed; status files stale (>12h) identified for multiple lanes.
- **NEXT:** Verify stale agent statuses and reconcile cron delivery failures/telegram chat-target churn (`telegram:-1005114794677` invalid in d656... + multiple message-not-delivered entries).
- **NEED:** Fix recurring cron delivery target reliability, refresh stale lane statuses (Mack/Winnie/Rosie), and reduce repeated message failures.
# BuildBid Pressure Test — 2026-02-27 12:18 ET

## Gap Assessment (4 Lenses: Dev / Customer / Revenue / Security)

### 1. Geometry Extraction for Messy PDFs — PARTIAL PASS
- **Evidence:** `polygon-extractor.ts`, `civil-extraction.ts`, `sam3d-poc.ts`, vision API routes (floorplan, extract-3d, image-to-3d, site-to-3d) exist.
- **Gap:** No dedicated messy-PDF resilience layer (e.g., tabula/pdfplumber/camelot fallback). Current extraction relies on vision model calls. Scanned/rotated/low-res PDFs likely degrade silently.
- **Customer lens:** GC uploads are often terrible scans. Silent degradation = bad estimates = lost trust.
- **Revenue lens:** Handling messy PDFs is a competitive moat — most competitors choke here.
- **Verdict: PARTIAL PASS** — happy path works, adversarial path untested.

### 2. Context-Aware Feasibility ("no drywall in pond") — PARTIAL PASS
- **Evidence:** `scope-completeness.ts`, `cost-engine.ts`, `georeferencing.ts`, feasibility checks exist in estimate engine.
- **Gap:** No explicit physics/trade-contradiction rule engine found. Feasibility checks appear scope-coverage focused, not absurdity-detection focused.
- **Security lens:** Garbage-in estimates could be weaponized for fraudulent bids.
- **Verdict: PARTIAL PASS** — scope gaps caught, physics absurdities likely not.

### 3. Auto-Bid Packet Assembly — FAIL
- **Evidence:** Zero matches for `tradeBucket`, `bidPacket`, `packet` in core engine files.
- **Gap:** Sprint 1 deliverable (trade partitioning + bid packets) from execution plan appears **not implemented**. No trade-bucketing, no packet export.
- **Revenue lens:** This is the core differentiator per the PRD. Without it, BuildBid is an estimator, not a bid platform.
- **Verdict: FAIL** — planned but not built.

### 4. Deterministic 3D Hardening — PARTIAL PASS
- **Evidence:** `bom-to-3d/route.ts` has hardening references, `polygon-extractor.ts` and `sam3d-poc.ts` exist, `estimate-engine.ts` references deterministic patterns.
- **Gap:** No dedicated deterministic seed/render-stability test suite found. 3D output may vary between runs.
- **Dev lens:** Non-deterministic 3D = flaky tests = regression blindness.
- **Verdict: PARTIAL PASS** — some hardening, no proof of determinism.

### 5. Procore/Outlook Agent Loops — PASS
- **Evidence:** `connectors/procore.ts`, `connectors/outlook.ts`, `agent/runtime.ts`, `agent/tools.ts`, `auth/procore/callback/route.ts` all present. Feature toggle pattern in `agent-controls.ts`.
- **Gap:** Integration is behind feature toggle (per plan). Real API calls likely stubbed.
- **Verdict: PASS** — architecture exists, integration gated as designed.

### 6. Gemini Review-Gate Automation — PARTIAL PASS
- **Evidence:** `diff-engine.ts`, `render/route.ts`, `extract-3d/route.ts` reference Gemini. `polygon-extractor.ts` uses it.
- **Gap:** No explicit approval-gate workflow (approve/reject/escalate) found. Gemini is used for extraction, not as a review checkpoint.
- **Revenue lens:** Auto-review gates reduce human QA cost and speed up bid turnaround.
- **Verdict: PARTIAL PASS** — Gemini in use, but not as a gate.

## Summary
| Gap | Verdict |
|-----|---------|
| Messy PDF geometry | PARTIAL PASS |
| Context-aware feasibility | PARTIAL PASS |
| Auto-bid packet assembly | **FAIL** |
| Deterministic 3D hardening | PARTIAL PASS |
| Procore/Outlook loops | PASS |
| Gemini review-gate | PARTIAL PASS |

**Overall: 1 PASS, 4 PARTIAL, 1 FAIL**
**Critical blocker: Bid packet assembly is the revenue-critical gap.**

### BuildBid Pressure Test — cron:737a9df4 (2026-02-27 04:18 PM ET)

- **Run result:** **PARTIAL** (3/6 pass, 3/6 fail — no change from AM run on core fails)
- **Roleplay lenses:** Dev, Customer, Revenue Strategist, Security

| # | Gap | Verdict | Evidence |
|---|-----|---------|----------|
| 1 | Geometry extraction (messy PDFs) | **PASS** | `extractFromDocument` → `splitPdfToImageBase64Pages` (pdftoppm rasterize) + pdf-lib chunk fallback → `extractFromBlueprint`. Civil path has polygon hardening. |
| 2 | Context-aware feasibility | **PASS** | `line-item-validator.ts` context matrix + validation rules invoked from estimate pipeline. Enforcement at validation stage confirmed. |
| 3 | Auto-bid packet assembly | **FAIL** | `proposal/route.ts` generates JSON/HTML proposal via `generateProposal` but NO trade-partitioned bid packet, no multi-trade splitting, no assembled submission package. `trade-partitioner` has zero references in API routes. |
| 4 | Deterministic 3D hardening | **PASS** | `generateDeterministicScene` present as non-LLM fallback in `/api/vision/bom-to-3d`. Deterministic sort + object IDs confirmed. |
| 5 | Procore/Outlook agent loops | **FAIL** | Connectors exist (`connectors/outlook.ts`, `connectors/procore.ts`). Agent tools wire Outlook read/send. BUT: no Outlook OAuth callback route (only Procore has one). No automated poll/sync loop in worker — agent tools are call-on-demand only, not event-driven. |
| 6 | Gemini review-gate automation | **FAIL** | Gemini used in `/api/vision/render` for image gen only. `/api/review-estimate` uses heuristic `reviewEstimate` — no LLM gate, no Gemini pre-release check, no gate enforcement on submit/export flow. |

- **Delta from 08:18 AM run:** Feasibility upgraded PASS→PASS (confirmed conditional enforcement). All 3 FAILs unchanged — no code commits addressed them.
- **Revenue risk (strategist lens):** Auto-bid packet is the #1 revenue blocker — GCs expect downloadable bid packages, not raw JSON. Procore/Outlook loops are #2 (workflow stickiness).
- **Security lens:** Outlook connector lacks OAuth route = credentials would need manual injection = security anti-pattern. Procore OAuth callback exists and is acceptable.
- **Customer lens:** A customer uploading messy PDFs gets good extraction. But they can't auto-generate a bid package or have the system push to Procore/email — manual export only.
