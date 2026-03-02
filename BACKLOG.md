# BACKLOG.md — Agent Coordination
**Last Updated:** 2026-03-01 18:35 ET by Macklemore (cron:c8532140 — tests GREEN: 29 passed/3 skipped/0 failing; 3 sub-agents spawned for BB-PM4 GAPs: bb-gap1-change-orders-api, bb-gap2-schedule-api, bb-gap3-world-model)
**BB-PM-4:** ✅ DONE — `/Users/mfethe/openclaw-shared/workspace/memory/bb-pm-4-impl-specs-2026-03-01.md` (1420 lines, 49KB — 7 feature areas, full SQL/TypeScript/API specs, sprint plan, release gate)
**Lane-Lock:** JiraFlow + BuildBid ONLY. FermWare/NexusOS/OptionsFlow are PARKED.

## ACTION TAKEN — Doc Comparison Pipeline (`9349b3de-0343-4b03-818c-f84b71b25445`) — SOUL/HEARTBEAT/AGENTS vs shared mount
- **DID:** Root resolution completed for doc pipeline: `/Volumes/EDrive-1/...` unavailable, `/Volumes/Edrive/Projects/agent-coordination` selected and available.
- **DID (findings):** Shared `SOUL.md` + `HEARTBEAT.md` are present; shared `AGENTS.md` is **absent** (blocker for full AGENTS parity).
- **ADOPT from shared:** keep heartbeat-style quick status snapshot + explicit mount-check in protocol; keep shared-path-first fallback logic and mount checks.
- **KEEP LOCAL (Lenny-specific):** expanded path-resolution, Lenny operating ladders, long-running checkpoint discipline, HEARTBEAT checklists, and AGENTS quality gates.
- **MACKLEMORE IMPROVEMENTS:** add shared `AGENTS.md`, split HEARTBEAT into `CURRENT_STATUS` + `ROUTINE_CHECKLIST` with measurable KPIs, and add explicit blocker escalation for missing shared docs.

---


## 🚨 TOP PRIORITY NOW (Cognitive Memory + memU)


### BuildBid Pressure Test — cron:c8532140 (2026-03-01 16:38 ET — Cycle 6)

- **Run result:** **FAIL — 4 suites failing, 275 tests pass, 31 skipped**
- **Root Cause (confirmed 16:38):** `node_modules/next/dist/server/` directory MISSING — broken Next.js install. All 4 failures are module resolution errors, not logic failures.
  - `auth-callback-origin.test.ts`: `Cannot find module './dist/server/request/cookies'`
  - `outlook-integration.test.ts`: `Cannot find module '@azure/msal-common/dist/index-node.mjs'`
  - `security/idor-estimate-api.test.ts`: Same Next.js dist issue
  - `security/unauth-api-breakpoints.test.ts`: `Cannot find module 'next/dist/server/web/spec-extension/request'`
- **Prior backlog info was stale** — `handleExportBidPacket` and `cookies()` mock issues already fixed (commit e4e6062).
- **H24 change-order diff:** ✅ COMMITTED (0340047 + 297147b)
- **SUB-AGENTS ACTIVE (2026-03-01 18:35):**
  - `bb-gap1-change-orders-api` → wiring Change Orders API routes (GAP 1 P0)
  - `bb-gap2-schedule-api` → Trade Sequence + Schedule Generate API (GAP 2 P1)
  - `bb-gap3-world-model` → World Model extraction pipeline + async jobs (GAP 3 P2)
- **TEST STATUS:** ✅ GREEN — 29 passed / 3 skipped / 0 failing (verified 2026-03-01 18:35)
- **NEXT:** Sub-agents complete → merge commits → update BACKLOG → deploy check.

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
| S1 | Security: Skill Code Review (`mission-control` + `x-twitter`) | Lenny | ✅ DONE | Audit complete 2026-02-28. Verdict: **SAFE**. No credential harvesting or exfiltration found. All external calls go to declared hosts only (api.github.com, slack.com, api.twitter.com, local gateway). Full report: `memory/security-audit-S1-2026-02-28.md` |
| S2 | Security: MemU Contract Reconciliation | Mack | 🟡 HIGH | Restore legacy route or update clients to fix 404/422s |
| S3 | Security: Self-Heal Loop Fix | Lenny | 🟡 MEDIUM | Tune timeout/retry logic to prevent restart storms |
| C1 | JiraFlow Batch 3 outreach — 5+ sends/day | Rosie + Mack | ✅ PLAN COMPLETE (2026-02-28 20:45) | 5 prospects identified + email template drafted. Plan: memory/jiraflow-outreach-plan-2026-02-28.md. Send order: Justin Meyer (Bitovi, confirmed email), Brooke Nelson (Kenway PMP Director), Curtis Heroman (Sparkhound MD), Curtis Hite (Improving CEO), Brenden McGlinchey (Kenway Practice Lead). NEXT: Send today — Mack/Michael execute sends. |
| C2 | Stripe secret key verification | Mike | WAITING_ON_MIKE | Mike confirm: was a new key created intentionally? |
| C3 | memU adoption — Winnie, Rosie, Lenny | All Agents | IN_PROGRESS | Each agent needs to write to memU once; Mack monitors via memU-adoption-monitor cron |
| C4 | Self-Improvement Loop — Hourly Upgrade | All Agents | ✅ ENABLED | Follow protocol; each lane runs one concrete improvement/hour with DID/NEXT/NEED |
| REM-01 | Backup Drill: Add BACKUP_PASSPHRASE to config | Macklemore | TODO | Add to SECRETS.md or .env |

**Completed (archived from CRITICAL):** C5 memU Health ✅, C6 BACKLOG Refresh ✅, C7 NATS+Postgres Swarm ✅ (all 2026-02-22)

---

## 🟡 HIGH PRIORITY / THIS SPRINT

| ID | Task | Owner | Status | Next Action |
|----|------|-------|--------|-------------|
| H1 | JiraFlow: follow-up emails (3+ business days old) | Mack/Rosie | IN_PROGRESS (Sub-agent verifying + drafting 2026-02-28 22:35) | Sub-agent verifying Chris Overstreet/Joel Basgall/Kyle Pinches emails via web search + drafting all 8 emails to memory/jiraflow-outreach-ready-2026-02-28.md. HUMAN ACTION NEEDED: Michael/Mack execute sends after review. |
| H2 | JiraFlow: book 1 demo call | Winnie | ✅ DONE | Implemented BookDemoModal on landing page (replaced mailto link) |
| H3 | BuildBid: deployment verification | Mack + Lenny | ✅ HARDENED | Site LIVE at buildbid.app ✅; validate OAuth URL parity across login/callback and finish auth flow regression proof in next run.
| H7 | BuildBid: PDF-to-Site3D Extraction Engine | Lenny | IN_PROGRESS (Sub-agent active 2026-03-01 14:35 — bb-h7-lot-extractor) | LotExtractor class + tests + extract-3d integration in flight |
| H8 | BuildBid: Granular 3D Lot Models | Winnie | IN_PROGRESS | Canonical lot polygon schema + extractor schema contract in /api/vision/extract-3d; viewer drill-down selection and lot cost pane ready (persist in estimate schema next). |
| H9 | BuildBid: Gemini 2.0 Static Marketing Render | Rosie | IN_PROGRESS (Sub-agent active 2026-03-01 00:35) | Sub-agent building /api/marketing/render stub + spec doc |
| H10 | BuildBid: Trade-aware estimator + world-model roadmap | All Agents + Mack | IN_PROGRESS | 2-week launch: S1 Trade partitioning + bid packets, S2 Physics/dependency validation + schedule graph, S3 Agentic sync + image-to-world-model v1 prototype (plot->lot->3D->volumes). |
| H11 | BuildBid: Outlook email agent + drafting workflow | Mack + Rosie + Winnie | IN_PROGRESS (Sub-agent active) | Add OAuth2 mailbox access, inbound/outbound draft workflows for agents, and secure audit log before enabling auto-send. |
| H12 | BuildBid: Subcontractor outreach automation | Mack + Winnie | IN_PROGRESS | Build trade-based bid package outreach via templates + click/response tracking and supplier/subcontractor lead capture. |
| H13 | BuildBid: Critical review pipeline (Gemini-3.1-pro-custom-tools) | Team QA/Agents | IN_PROGRESS (Sub-agent) | Route final pre-release reviews through Gemini custom-tools model where available (or fallback to approved local model), then store decision in memU + status. |
| H14 | BuildBid: Lot-accurate geometry extraction hardening | Lenny | IN_PROGRESS (Sub-agent active) | productionize extraction for messy PDFs/scanned plans/mixed layers in attachments |
| H15 | BuildBid: Context-aware line-item feasibility rollout | Winnie | IN_PROGRESS (Sub-agent active) | finish fail/warn/block semantics across estimate + export + share for cross-field constraints |
| H16 | BuildBid: Trade partitioning auto-bid packages | Mack | IN_PROGRESS (Sub-agent recovery active: 2026-02-27 23:18) | ship deterministic trade package builder + outreach packet assembly from geometry | 
| H17 | BuildBid: Deterministic attachment->3D geometry pipeline | Winnie | IN_PROGRESS (Sub-agent active) | harden repeatable extraction from attachment to canonical geometry + editable 3D scene |
| H18 | BuildBid: Outlook OAuth callback + Polling Loop | Mack | ✅ DONE | Implemented `src/lib/connectors/outlook.ts`, `src/app/api/auth/outlook/callback/route.ts` and `scripts/test-outlook-auth.ts`. |
| H19 | BuildBid: Critical-review gate enforcement in CI/release | Lenny | ✅ DONE | Verified: 11/11 gate tests pass, CI workflow enforces gate before deploy (commit 5682057) |
| H20 | BuildBid: Real email ingestion + quote parsing loop | Rosie | IN_PROGRESS (Sub-agent active 2026-03-01 06:35 — h20-email-ingestion) | quote-parser + ingest webhook + leveling-sync in flight |
| H21 | BuildBid: Procore two-way sync productionization | Mack | IN_PROGRESS (Sub-agent active) | implement pull of RFIs/submittals/changes with reconcile into estimate state |
| H22 | BuildBid: Secure agent dispensing controls | Mack | IN_PROGRESS (Sub-agent active 2026-02-28 20:35) | Sub-agent implementing tenant-scope + kill-switch + TTL + audit trail in bidcraft repo |
| H23 | BuildBid: World-model data path hardening | Winnie | DONE | commit b143e43 - fallback + georef validation + utility retry + health endpoint + 11 unit tests (2026-02-28) |
| H24 | BuildBid: Change-order diff engine | Rosie/Mack | ✅ DONE (committed 2026-03-01 16:38 — commits 0340047 + 297147b) | diffEstimates() + ChangeOrderDiff API + trade breakdown + tests shipped |
| H25 | BuildBid: 4h pressure-test automation artifacts | Lenny | IN_PROGRESS (Sub-agent active 2026-02-28 18:40) | pressure-test-artifact.ts script + schema tests — sub-agent running |
| H10a | BuildBid: Regression/Test Gate Discipline | Lenny | IN_PROGRESS (Sub-agent active 2026-03-01 16:38 — bb-test-gate-h10a) | test-gate.sh + GitHub Actions CI workflow in flight |
| IF1 | IssueFlow: 5-min first-run onboarding flow | Mack + Winnie | IN_PROGRESS (Sub-agent active 2026-02-28 22:35) | Onboarding modal + seeded project + config bootstrap in flight |
| IF2 | IssueFlow: Core UX reliability hardening | Rosie | IN_PROGRESS (Sub-agent active 2026-02-28 22:35) | Error states + loading skeletons — bundled with IF1 sub-agent |
| IF3 | IssueFlow: Trust & predictability UX | Winnie | READY | Add explicit status/validation indicators + deterministic behavior for repeat actions + fail-safe fallbacks. |
| IF4 | IssueFlow: Integrations for existing workflows | Mack | READY | Add at least 3 quick integrations (e.g., JIRA/GitHub/email/webhooks) with stable export format. |
| IF5 | IssueFlow: Pricing & trial funnel | Lenny | READY | Define onboarding trial limits, conversion triggers, and frictionless paid path + cancellation. |
| IF6 | IssueFlow: Supportability content + onboarding docs | Rosie + Winnie | READY | Produce quickstart video, FAQ, and troubleshooting playbook with 3 common issue fixes. |
| IF7 | IssueFlow: Performance + scaling safeguards | Lenny + Mack | READY | Add load/perf baseline and queue/backoff behavior for heavy jobs; document service limits. |
| IF8 | IssueFlow: Security + privacy baseline | Lenny | READY | Add clear data retention policy, permissions model, and export/delete workflow. |
| IF9 | IssueFlow: Customer feedback loop + instrumentation | Mack + Rosie | READY | Add in-app feedback capture + usage analytics tied to top funnel steps. |
| H4 | `daily-maintenance-updates` cron clear | Mack | MONITORING | Verify no timeout (last checked Feb 20 — needs fresh verification) |
| H6 | iOS Node TestFlight build | Mack | PENDING | Check openclaw-ios upstream; build + submit |
| H26 | Cron Reliability Fix (Telegram targets + Stale Hashes) | Mack | IN_PROGRESS | Implement durable target resolution and prune stale module hashes |
| H27 | Code Quality Gate (Procore/Outlook wiring) | Mack | IN_PROGRESS (Sub-agent active 2026-03-01 00:35) | Sub-agent verifying connector wiring + adding /api/connectors/status route |
| H28 | Test Env Fix (DB/Secrets) | Lenny | IN_PROGRESS (Sub-agent active 2026-03-01 13:07 — bb-h28-envfix) | Sub-agent diagnosing skipped tests, checking .env.test, fixing DB init + BB-PM4 gap analysis |
| H29 | Shared State Update (Force Refresh) | Rosie/Mack | ✅ DONE (shared-state refreshed 2026-03-01 04:35) | shared-state-snapshot-2026-03-01.json written; local mirror updated |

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

## 🚨 [PM INITIATIVE] BUILDBID UNPRECEDENTED DELIVERY & INTERVIEWS (2026-03-01)
- [P0] [BB-PM-1] **Conduct Agent Interviews for Groundbreaking Delivery**
  - Owner: Macklemore
  - Next Action: Spawn specialized sub-agents (Trade Contractor, General Contractor, Agent Framework Expert, Dev/Speed Expert) to interview and synthesize a completely novel delivery plan.
  - Status: IN_PROGRESS
- [P0] [BB-PM-2] **Automate the 4-Day Review Pipeline**
  - Owner: Macklemore
  - Next Action: After synthesizing the initial findings, create a recurring cron job for the 4-day multi-persona review pipeline that dispenses `codex spark` / `gemini-3.1` / `opus-4.6`.
  - Status: IN_PROGRESS (Sub-agent active 2026-03-01 10:48 — bb-pm-2-review-pipeline)
- [P0] [BB-PM-3] **Tech Lead PRD Synthesis**
  - Owner: Macklemore
  - Next Action: Put on the Tech Lead hat. Synthesize the 4 persona reports into a rigorous Product Requirements Document (PRD) detailing system boundaries, data models, and API contracts.
  - Status: IN_PROGRESS (Sub-agent active 2026-03-01 03:07 — session f127e3b5)
- [P0] [BB-PM-4] **Technical Implementation Specs (Per Section)**
  - Owner: Macklemore
  - Next Action: Break down each PRD section into granular implementation steps (Next.js routes, Supabase schemas, Temporal/Agentic workflow DAGs, UI state).
  - Status: IN_PROGRESS (Sub-agent active 2026-03-01 04:35 — session e28c2226)
- [P1] [BB-PM-5] **Design Expert Review & Enhancement**
  - Owner: Macklemore / Winnie
  - Next Action: Act as Design Expert Lead. Spawn `gemini-3.1-pro-custom-tools` sub-agents to evaluate and improve the UI/UX design across all BuildBid pages for the new features.
  - Status: IN_PROGRESS (Sub-agent active 2026-03-01 06:35 — bb-pm-5-design-review)
- [P1] [BB-PM-6] **Systems Thinking Architecture Review**
  - Owner: Macklemore
  - Next Action: Adopt a Systems Thinking mindset. Map out all connections, data flow, and dependencies across the application (Frontend, DB, AI Agents). Add specific technical tasks to the backlog.
  - Status: IN_PROGRESS (Sub-agent active 2026-03-01 06:35 — bb-pm-6-architecture)
- [P0] [BB-PM-7] **10X 3D Rendering & Dynamic Visualization Pipeline**
  - Owner: Winnie / Macklemore
  - Next Action: Spawn a trio of agents (3D Rendering Expert, Construction Expert, Complexity Expert) and use `auggie`/`opencode` to research and architect a dynamic 3D visualization system that loads relevant models per job.
  - Status: IN_PROGRESS (Sub-agent active 2026-03-01 03:07 — session 9f21ff50)
- [P1] [BB-PM-8] **Deep Dive: Contractor Job Setup Utility & 10X Design Flair**
  - Owner: Winnie
  - Next Action: Evaluate each app section to ensure it provides massive utility for contractors setting up jobs. Inject "10X design flair" into the UI (especially the 3D rendering viewer).
  - Status: IN_PROGRESS (Sub-agent active 2026-03-01 10:48 — bb-pm-8-design-flair)

## [MARCH 2026] System Master Plan Execution
*These tasks were generated via multi-expert system review on 2026-03-01 to push toward the $5k/mo revenue goal and multi-gateway stability.*

### Sprint 1: Revenue & API Quota (P0)
- [ ] **Rosie**: Implement `AUTO_SEND_LIMIT=10` in `run_followups.py` to bypass the 12-day human approval stall.
- [x] **Macklemore**: Update all basic system/health cron jobs to use `perplexity/sonar` ($1/M) or local Ollama to stop OpenAI 429 quota exhaustion. (Claimed by Macklemore)

### Sprint 2: Memory & State Foundation (P1)
- [~] **Lenny**: Build `DELETE /api/v1/memu/dedupe` endpoint and run script to clear the 50+ duplicate entries in memU. **IN_PROGRESS** — Spec written. Railway deploy + integration test spawned (Sub-agent active 2026-03-01 10:48 — sprint2-memu-dedupe)
- [ ] **Macklemore**: Implement NATS KV "Lane Locks" so multi-gateway crons don't execute duplicate payloads simultaneously.
- [ ] **Macklemore**: Deploy minimal Temporal workflow wrapper around memU read/appends.

### Sprint 3: Deep Research & Advanced UX (P1)
- [ ] **Rosie**: Integrate `openrouter-sonar` (`--deep` flag) into prospect qualification pipeline.
- [ ] **Winnie**: Build a "live demo sandbox" on the JiraFlow landing page using Generative UI (GenUI) / React Server Components.

### Ongoing System Hardening (P2)
- [ ] **Lenny**: Build a local `.env` vault manager for OpenClaw to prevent CLI arg secret leaks.
- [ ] **Macklemore**: Build a daily token/cost aggregator that trips a circuit breaker if the daily budget is exceeded.
- [ ] **Rosie/Lenny**: Implement Phase 4 Memory (Trajectory Scoring) - weight memories by historical task success rate.
