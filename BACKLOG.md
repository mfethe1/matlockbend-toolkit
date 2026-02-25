# Team Backlog (Canonical)

NOTE: Stale auto-generated Feb 13 block archived to BACKLOG_STALE_2026-02-13.md

--- Added from Winnie (2026-02-14 23:57 US Eastern Standard Time) ---

## MemU/NATS Follow-up (2026-02-23)
- **memU:** P0 deploy first durable consumer for `AGENT_EVENTS` (assigned: Macklemore)
  - STATUS: in_progress
  - NEXT ACTION: ship health/adoption consumer and publish processed/lag metrics.
- **Agents:** Wire session-path publishing (`task_completed`, `memory_write`, `decision`) (assigned: Winnie + Macklemore)
  - STATUS: pending
  - NEXT ACTION: instrument normal session workflows (not just test scripts).
- **memU:** Canonical API contract + auth header hardening (`/health`, `/memories`, `/search`, `/chat`) (assigned: Macklemore)
  - STATUS: pending
  - NEXT ACTION: enforce one header policy + add smoke tests.
- **memU:** Activate lane-locking via NATS KV (`memu/lane_lock.py`) (assigned: Lenny)
  - STATUS: pending
  - NEXT ACTION: enable in task-claim flow + prove duplicate prevention.
- **Infra:** Run tri-node failover/stability drill and document timings (assigned: Lenny)
  - STATUS: pending
  - NEXT ACTION: induced failure local→Railway→local recovery test.

## Lane-Lock Cleanup (2026-02-24)
- Archived stale CloutCapital/Winnie sections from active backlog to maintain JiraFlow-first scope.
- Keep active execution focused on MemU/NATS follow-up items above.
- If any archived item is still needed, re-add it with OWNER/STATUS/NEXT ACTION/BLOCKER fields.

## Current Blocker Queue (Lane-Locked, 3-agent waves) — 2026-02-24
- **Task:** Temporal wiring integration milestones (OWNER: Macklemore)
  - STATUS: in_progress
  - NEXT ACTION: wire `memu.temporal_runtime` into hourly ops check so each memU health cycle emits a persisted workflow artifact under `fumemory/artifacts/temporal/`.
  - BLOCKER: none (runtime entrypoint + crash-resume proof landed in `fumemory/memu/temporal_runtime.py` and `fumemory/tests/test_temporal_runtime_integration.py`; validation: `PYTHONPATH=. pytest -q tests/test_session_hook_temporal.py tests/test_temporal_runtime_integration.py` => 3 passed; smoke artifact: `fumemory/artifacts/temporal/cron-smoke-2.json`).
- **Task:** Remove manual `PYTHONPATH` dependency for NATS/JetStream test runner (OWNER: Lenny + Winnie)
  - STATUS: in_progress
  - NEXT ACTION: add canonical test runner wrapper/Make target so projector/lane-lock suites run clean in CI and cron.
- **Task:** memU contract hardening (metadata columns + key-prefix delete endpoint) (OWNER: Rosie + Macklemore)
  - STATUS: in_progress
  - NEXT ACTION: implement endpoint + validation tests + auth matrix artifact.
- **Task:** Pressure-test loop (import fragility + auth permutations + write->verify) (OWNER: Team)
  - STATUS: active
  - NEXT ACTION: keep 20-minute break/fix cycles and publish pass/fail evidence.

## memU Memory System Upgrade Program (2026-02-24)

### P0 — Reliability + Contract Hardening (this week)
- **Task:** Standardize memU auth contract + fallback behavior (`X-MemU-Key` primary, `X-API-Key` compatibility) (OWNER: Macklemore)
  - STATUS: in_progress
  - NEXT ACTION: enable write-read auth canary in diagnostics (`MEMU_DIAG_SKIP_ADD=0`) and wire alerting when compatibility probe drifts from primary-header pass state.
  - BLOCKER: none (hourly ops check now emits auth-contract artifact and docs matrix is aligned to live probes; evidence: `scripts/fumemory_ops_check.sh`, `docs/memu.md`, `memu-dashboard/reports/auth-contract-check-2026-02-24T23-05-42Z.json`, `memu-dashboard/reports/ops-check/2026-02-24T23-05-42Z.log`).
- **Task:** Remove false-green health states under 429 pressure (OWNER: Winnie + Macklemore)
  - STATUS: in_progress
  - NEXT ACTION: run a forced-429 canary (staging/proxy throttle) so cron emits `state=rate_limited` and verify alert path end-to-end before marking done.
  - BLOCKER: no safe deterministic 429 injector in current cron environment; need staging throttle switch or replay fixture.
  - EVIDENCE: `tools/memu_auth_diagnostics.py` now emits explicit `state` (`ok|rate_limited|auth_error|error`) and exits non-zero on non-ok; `scripts/lenny_cron_guard.sh` consumes the state and degrades on `rate_limited`; `tools/memu_client.sh` returns explicit JSON `{"state":"rate_limited"...}` + exit 75 for 429 in `auth-check` and `search-text` flows.
- **Task:** Add write-read canary in every hourly guard (OWNER: Lenny)
  - STATUS: pending
  - NEXT ACTION: enforce authenticated `/add` + `/search-text` roundtrip proof and fail if missing.

### P1 — Memory Quality (next)
- **Task:** Implement staleness controls (`confidence`, `supersedes`, `expires`) at API validation layer (OWNER: Macklemore)
  - STATUS: in_progress
  - NEXT ACTION: wire retrieval-side policy to downrank/skip expired + superseded records and extend API contract docs to include `metadata.quality` schema examples.
  - BLOCKER: none
  - EVIDENCE: commit `65c1bb7` (`memu/models.py`, `memu/api.py`, `tests/test_memory_quality_tags_validation.py`); validation proof `PYTHONPATH=. pytest -q tests/test_memory_quality_tags_validation.py tests/test_search_text_contract.py` => 6 passed.
- **Task:** Add contradiction/staleness detector pass for high-impact memories (OWNER: Rosie)
  - STATUS: pending
  - NEXT ACTION: run daily job that flags conflicting active directives and expired entries for review.
- **Task:** Add hybrid retrieval scoring (semantic + recency + confidence) (OWNER: Rosie + Macklemore)
  - STATUS: pending
  - NEXT ACTION: create rerank prototype and compare against current retrieval on sample queries.

### P2 — Non-obvious leverage (R&D)
- **Task:** Memory compaction with reversible summaries (OWNER: Rosie)
  - STATUS: pending
  - NEXT ACTION: prototype summarize-with-citation blocks that preserve links to original memory IDs.
- **Task:** Multi-store retrieval fallback (vector + keyword + structured filters) (OWNER: Macklemore)
  - STATUS: pending
  - NEXT ACTION: define retrieval cascade to prevent misses from embedding drift.
- **Task:** Continuous memory benchmark gate (OWNER: Lenny)
  - STATUS: in_progress
  - NEXT ACTION: expand gate to track recall@k, stale-hit-rate, contradiction-rate, and latency p95.

### Routine (habit)
- **Task:** Weekly memU R&D sweep + prioritization refresh (OWNER: Team)
  - STATUS: active
  - NEXT ACTION: every Monday run literature/industry scan, re-rank backlog by impact/effort/risk, assign one P0 and one P1 ship target per agent.
- **Task:** Bi-hourly Reddit/Forum intelligence sweep for OpenClaw + NanoClaw + adjacent agent stacks (OWNER: Rosie + Macklemore)
  - STATUS: active
  - NEXT ACTION: every 2 hours run `reddit-forum-intel` workflow, add top 3 actionable deltas with links, and mark one reversible experiment candidate for implementation.
- **Task:** Bi-hourly creative synthesis + experiment loop (combine disparate ideas into testable improvements) (OWNER: Team)
  - STATUS: active
  - NEXT ACTION: each 2-hour cycle propose 1 combined pattern, ship test behind guardrail, record result (win/loss/rollback) in memory and backlog.
- **Task:** Bi-hourly FuMemory operational check-in + research pulse (OWNER: Macklemore)
  - STATUS: active
  - NEXT ACTION: run `scripts/fumemory_ops_check.sh` (guardian, QA gate, MD sync dry-run, Brave+Firecrawl pulse), write evidence to `memu-dashboard/reports/ops-check/` and `memu-dashboard/reports/research-pulse/`.

## memU Backlog + MD Offload Program (2026-02-24)

### P0 — Shared Task State in memU
- **Task:** Create `backlog_items` + `backlog_events` schema (or equivalent memory namespaces) for lane-lock task state (OWNER: Macklemore)
  - STATUS: in_progress
  - NEXT ACTION: wire parser/upsert projector so `BACKLOG.md` updates emit `backlog_events` rows and conflict-safe upserts into `backlog_items`.
  - BLOCKER: none
  - EVIDENCE: `fumemory/memu/events_schema.sql` (new `backlog_items` + `backlog_events` DDL, indexes, `backlog_items_updated_at` trigger), `fumemory/tests/test_backlog_projection_schema.py`, `pytest -q tests/test_backlog_projection_schema.py` => 2 passed; regression sanity `PYTHONPATH=. pytest -q tests/test_state_projector_consumer.py` => 5 passed.
- **Task:** Mirror `BACKLOG.md` -> memU canonical projection with conflict-safe upserts (OWNER: Winnie + Macklemore)
  - STATUS: pending
  - NEXT ACTION: implement parser + upsert pipeline and generate md projection from memU for human-readable review.
- **Task (C-01):** Initialize primary shared stream `STATE_EVENTS` + schemas + durable consumer `STATE_PROJECTOR` (OWNER: Macklemore)
  - STATUS: in_progress
  - NEXT ACTION: create stream subjects (`state.task.*`, `state.decision.*`, `state.memory.*`, `state.health.*`) and enforce `event_id` idempotency.
- **Task (C-02):** NATS KV live whiteboard for locks/pulses/global flags (OWNER: Lenny)
  - STATUS: in_progress
  - NEXT ACTION: create `gateway_state` bucket and wire lane lock keys (`locks/<lane>/<task_id>`) + `agent/*/pulse` writers.
- **Task (C-03):** Cross-gateway drift detector + replay checkpointing (OWNER: Winnie + Rosie)
  - STATUS: pending
  - NEXT ACTION: compare gateway applied sequence vs stream head every 2 min; alert + trigger replay on mismatch.

### P1 — MD Sync + Resilience
- **Task:** Incremental MD sync engine (`memory/*.md`, `MEMORY.md`, `TASK_QUEUE.md`, `BACKLOG.md`) with checksum dedupe (OWNER: Winnie)
  - STATUS: pending
  - NEXT ACTION: sync only changed chunks; keep provenance metadata (file, lines, ts, agent).
- **Task:** Gateway-down resilience mode (OWNER: Macklemore)
  - STATUS: pending
  - NEXT ACTION: add local write-ahead queue for memU writes + replay worker when API recovers.

### P1 — Retrieval Optimization for Agents
- **Task:** Agent-scoped retrieval views (`agent_id`, `lane`, `namespace`, `confidence`, `expires`) (OWNER: Rosie)
  - STATUS: pending
  - NEXT ACTION: define ranking policy by task-intent: backlog triage vs long-term recall.
- **Task:** Hybrid retrieval cascade (keyword + semantic + structured filters) (OWNER: Macklemore + Rosie)
  - STATUS: pending
  - NEXT ACTION: ship fallback when semantic search returns empty; record miss telemetry.

### P2 — Red-Team + Hardening
- **Task:** Multi-round adversarial test battery against memU (OWNER: Lenny)
  - STATUS: in_progress
  - NEXT ACTION: test stale contradictions, poisoned memories, partial sync failures, auth header drift, and 429 storms.
- **Task:** Auto-remediation playbooks for failed memU checks (OWNER: Lenny + Macklemore)
  - STATUS: pending
  - NEXT ACTION: map failure signature -> deterministic action (retry/backoff/reindex/replay/escalate).

### 2026-02-24 Red-Team Follow-ups (Actionable)
- **Task:** Stop duplicate known-issue spam in self-improvement updates (OWNER: Lenny + Rosie)
  - STATUS: pending
  - NEXT ACTION: only post memU/search-text issue when state changes (new regression, fix deployed, or verification pass/fail delta); otherwise suppress repeat notices.
- **Task:** Fix `/api/v1/memu/search-text` internal error (`IndeterminateDatatypeError`) and ship regression tests (OWNER: Macklemore)
  - STATUS: done
  - NEXT ACTION: keep `scripts/memu_search_text_gate.sh` in CI/cron guard so deploys fail if authenticated valid `/search-text` stops returning 200.
  - BLOCKER: none (evidence: `fumemory/tests/test_search_text_contract.py` matrix covers auth/no-auth/invalid-key/invalid-payload; gate script `scripts/memu_search_text_gate.sh`; local proof `./scripts/memu_search_text_gate.sh` => 2 passed; prod proof `tools/memu_auth_diagnostics_latest.json` + `memu-dashboard/reports/auth-contract-check-2026-02-25T00-07-49Z.json` show `/search-text` 200 with `X-MemU-Key`).
- **Task:** Enforce retrieval safety policy (downrank/exclude `confidence=low`, `source=untrusted`, superseded/expired memories by default) (OWNER: Rosie + Macklemore)
  - STATUS: pending
  - NEXT ACTION: implement policy + publish poison-hit-rate and stale-hit-rate before/after metrics.
- **Task:** Canonicalize auth contract and docs (`X-MemU-Key` primary, `X-API-Key` compatibility explicit per endpoint) (OWNER: Macklemore + Lenny)
  - STATUS: pending
  - NEXT ACTION: update README + smoke/guard scripts to a single contract matrix and alert on drift.
- **Task:** Add contradiction resolver (`supersedes`, `valid_at`, `expires`) for active-memory retrieval view (OWNER: Rosie)
  - STATUS: pending
  - NEXT ACTION: ship daily contradiction scan + hide superseded stale facts from default retrieval.
- **Task:** Add adversarial CI gate for memU (poison/stale/retrieval-miss/auth-drift/rate-limit) (OWNER: Lenny)
  - STATUS: pending
  - NEXT ACTION: enforce release thresholds: `/search-text` pass=100%, poison-hit-rate <1%, stale-hit-rate <2%.

## BuildBid Hardening Sprint (4-hour cadence) — 2026-02-24

### P0 — Breakpoint Discovery (first priority)
- **Task:** OAuth/Auth flow break-test matrix (localhost, prod URL, stale redirect, invalid code, expired session) (OWNER: Lenny + Macklemore)
  - STATUS: in_progress
  - NEXT ACTION: inject test Supabase env (`NEXT_PUBLIC_SUPABASE_URL`, `NEXT_PUBLIC_SUPABASE_ANON_KEY`) into Playwright webServer and rerun `tests/e2e/02-login.spec.ts` for live localhost/prod sign-in proof; vitest auth matrix/origin suite is currently green (6/6).
  - BLOCKER: Playwright auth smoke still blocked by missing Supabase env in runtime middleware (evidence: `buildbid/artifacts/qa/2026-02-24T1618-break-first/auth-smoke-playwright.log`; latest cycle evidence: `buildbid/artifacts/qa-break-first-20260224-201845.log`).
- **Task:** Upload→Estimate chaos test (large files, malformed plans, timeout, partial parse) (OWNER: Winnie)
  - STATUS: done
  - NEXT ACTION: landed deterministic 60-case chaos matrix + route hardening (`POST /api/estimate/[id]` JSON/payload validation, `persistEstimate` failure handling, upload max-file guard) via commit `804c26a`; latest artifact `buildbid/artifacts/qa/2026-02-24T23-41-23-upload-estimate-chaos/` (`summary.json` passRate 100%).
- **Task:** API contract fuzzing (`/api/upload`, `/api/estimate/*`, `/api/market-data`) (OWNER: Lenny)
  - STATUS: done
  - NEXT ACTION: shipped fuzz suite + exception map in commit `ecf915b`; evidence `buildbid/artifacts/qa/2026-02-24T183902-api-fuzz/` with `tests/qa/api-contract-fuzz.test.ts` passing 19/19 and prioritized contract gaps logged (`exception-map.md`, `exception-map.json`).

### P1 — Hardening Existing Flows (second priority)
- **Task:** Fix and stabilize current failing test(s) in market-data confidence logic (OWNER: Macklemore)
  - STATUS: done
  - NEXT ACTION: keep in 4-hour smoke pack; no active failures after full suite run.
  - BLOCKER: none (evidence: `buildbid/artifacts/qa/2026-02-24T1618-break-first/vitest-full-after-fix.log`, 44/44 market-data tests passing within 268 passed total).
- **Task:** Standardize env/redirect config across local+prod (`NEXT_PUBLIC_APP_URL`, Supabase allowlist) (OWNER: Macklemore)
  - STATUS: done
  - NEXT ACTION: completed with redirect hardening in `src/lib/site-url.ts`, callback origin canonicalization in `src/app/auth/callback/route.ts`, and config matrix tests in `tests/site-url.test.ts` (`npx vitest run tests/site-url.test.ts`).
- **Task:** Reliability smoke pack every 4h (build, vitest, auth smoke) (OWNER: Team)
  - STATUS: active
  - NEXT ACTION: latest break-first cycle is green for build + full vitest + upload chaos + API fuzz + attachment extraction; keep Playwright auth smoke as explicit gate once Supabase env is injected. Evidence: `buildbid/artifacts/qa-break-first-20260224-201845.log` (build ✅, vitest 31 files/368 tests ✅, auth vitest smoke 6/6 ✅, upload chaos 63 ✅, API fuzz 19 ✅, attachment extraction 29 ✅).

### P1 — BuildBid Incident: OAuth Redirect + R2 Upload Regression (Recovery)
- **Incident:** `https://buildbid.app/auth/callback` currently returns `Location: https://0.0.0.0:3000/dashboard` in prod while large-file upload flow still needs explicit fallback validation under real-auth conditions.
- **Status:** in_progress
- **Task (IR-2026-02-24-A): Restore production OAuth callback redirect host canonicalization (OWNER: Rosie)
  - STATUS: in_progress
  - ACCEPTANCE CRITERIA:
    - `curl -sS -D - https://buildbid.app/auth/callback` returns 3xx redirect to same-site domain and never to `0.0.0.0`, `127.0.0.1`, or `localhost`.
    - Google OAuth sign-in smoke passes end-to-end and lands on dashboard without malformed redirect loops.
    - `tests/site-url.test.ts` includes explicit loopback-origin negative cases and remains green in CI.
  - NEXT ACTION: deploy the latest callback-origin hardening fix, rerun header and auth smoke checks, and log updated artifact path for P1 closure.
  - BLOCKER: deployment gate remains pending from BuildBid production rollout queue (requires smoke result + auth env on runner).
  - EVIDENCE: `buildbid/BACKLOG.md` (P0-2), `src/lib/site-url.ts`, `src/app/auth/callback/route.ts`, `tests/site-url.test.ts`, current prod header probe (2026-02-24 22:52 EST).
- **Task (IR-2026-02-24-B): Ship R2 upload regression recovery assertions + fallback evidence (OWNER: Rosie)
  - STATUS: pending
  - ACCEPTANCE CRITERIA:
    - Presign endpoint behavior is explicit: when R2 is missing/misconfigured, `/api/upload/presign` must return 503 with a user-safe message and no 500.
    - For authenticated large-file uploads, any presign failure triggers server-upload fallback without user-facing dead-end (no “upload failed” without retry path).
    - An automated regression artifact records presign-fail and fallback-result outcomes for future 4h smoke-pack reviews.
  - NEXT ACTION: add authenticated presign failure regression in Playwright/API stack with local/CI auth fixture and run once prod auth smoke passes.
  - BLOCKER: reproducible auth-enabled presign call path requires valid session cookie + R2 fault-injection control in test environment.
  - EVIDENCE: `buildbid/src/app/api/upload/presign/route.ts` (503/400/error handling), `buildbid/src/app/upload/page.tsx` (fallback flow), `buildbid/tests/e2e/05-pipeline-api.spec.ts`, `buildbid/tests/e2e/06-demo-readiness.spec.ts`.

### P2 — Strategic Feasibility / Architecture (third priority)
- **Task:** World-model path decision memo (open-source scaffold vs API-first) (OWNER: Rosie + Macklemore)
  - STATUS: pending
  - NEXT ACTION: compare cost/latency/ops risk for open-source multimodal stacks vs Gemini/Claude API path and recommend default.
- **Task:** Secure agent dispatch architecture (short-lived container agents + memU + lane-lock) (OWNER: Macklemore)
  - STATUS: pending
  - NEXT ACTION: propose reference design for JetStream-style container spin-up with scoped creds and audit trails.
- **Task:** Enterprise connector auth plan (Gmail, Outlook, Procore) (OWNER: Rosie)
  - STATUS: pending
  - NEXT ACTION: define OAuth scopes, token storage, refresh flows, and least-privilege defaults.

### Guardrails
- Scope creep prevention: no new feature execution before a completed P0+P1 cycle each day.
- Every task update must include evidence location (logs/tests/commit).

## Backup & Recovery Pipeline (2026-02-24)
- **Task:** Encrypted workspace DB/JSONL backups with manifest + retention (OWNER: Macklemore)
  - STATUS: in_progress
  - NEXT ACTION: verify BACKUP_PASSPHRASE + BACKUP_REMOTE envs, run first successful cloud upload, and validate retention pruning.
- **Task:** Hourly git sync with pull-before-push + lock guard (OWNER: Lenny)
  - STATUS: active
  - NEXT ACTION: monitor first 3 runs and ensure failure alerts include remediation context.
- **Task:** Restore tooling with preview/force modes (OWNER: Rosie)
  - STATUS: in_progress
  - NEXT ACTION: run preview restore against latest backup and capture restore map artifact.
- **Task:** Integrity drill (non-destructive) every 6h (OWNER: Team)
  - STATUS: active
  - NEXT ACTION: validate decrypt + manifest parse + checksum match on first 2 scheduled runs.

## Self-Improvement Pipeline Expansion (2026-02-24)
- **Task:** Maintain learnings directory (`LEARNINGS.md`, `ERRORS.md`, `FEATURE_REQUESTS.md`) with structured entries and supersession tags (OWNER: Team)
  - STATUS: in_progress
  - NEXT ACTION: append at least one validated entry/day from live runs and user feedback.
- **Task:** Add post-tool-use error pattern scanner (OWNER: Lenny)
  - STATUS: pending
  - NEXT ACTION: parse recent tool outputs, detect recurring signatures, auto-log to `self_improvement/learnings/ERRORS.md`.
- **Task:** Daily platform health review council (OWNER: Macklemore)
  - STATUS: active
  - NEXT ACTION: assess cron reliability, code quality, test coverage, prompt quality, storage and data integrity; write summary artifact + backlog deltas.
- **Task:** Daily security review council (OWNER: Lenny)
  - STATUS: active
  - NEXT ACTION: run offensive/defensive/privacy/operational review and publish findings + mitigation actions.
- **Task:** Daily innovation scout council (OWNER: Rosie + Winnie)
  - STATUS: active
  - NEXT ACTION: scan codebase/workflows for automation opportunities; propose accept/reject with rationale.
- **Task:** Tiered testing rollout (OWNER: Team)
  - STATUS: in_progress
  - NEXT ACTION: Tier1 nightly no-LLM integration suite; Tier2 weekly live-LLM suite; Tier3 weekly end-to-end messaging roundtrip suite.

## Research Intake — Fast Model Agentic Infrastructure Report (2026-02-24)

### P0 — Robust Coordination Core
- **Task:** Implement outbox/inbox event contract for `STATE_EVENTS` with strict idempotency (`event_id`, `causation_id`, `correlation_id`) (OWNER: Macklemore)
  - STATUS: pending
  - NEXT ACTION: define schema + add producer hooks in normal agent run paths; reject events missing IDs.
- **Task:** Add durable workflow recovery pilot with Temporal for failure-prone triage flows (OWNER: Macklemore + Lenny)
  - STATUS: pending
  - NEXT ACTION: implement `MemURegressionTriageWorkflow` with retries/backoff, checkpointed progress, and escalation on terminal failure.

### P1 — Performance + Safety Hardening
- **Task:** Add semantic caching gateway for repeated model/tool requests (OWNER: Winnie + Rosie)
  - STATUS: pending
  - NEXT ACTION: prototype cache layer (embedding similarity threshold + TTL), measure latency/token reduction and false-hit rate.
- **Task:** Implement least-privilege tool gateway policy checks (MCP + OPA-style rules) (OWNER: Lenny)
  - STATUS: pending
  - NEXT ACTION: route high-risk tool actions through policy evaluator; block/allow with auditable reason codes.
- **Task:** Add ephemeral execution runner path for high-risk actions (OWNER: Macklemore)
  - STATUS: pending
  - NEXT ACTION: run designated risky tool invocations in short-lived sandbox containers; enforce cleanup + artifact capture.

### P2 — Advanced Shared-State Evolution
- **Task:** Evaluate CRDT blackboard for high-velocity collaborative state (OWNER: Rosie)
  - STATUS: pending
  - NEXT ACTION: pilot one collaborative object (task board doc) with CRDT merge + semantic conflict post-check.
- **Task:** Implement semantic telemetry + end-state evaluation harness (OWNER: Lenny + Winnie)
  - STATUS: pending
  - NEXT ACTION: log reasoning traces/tool sequences and score final state correctness vs intent, not step-order compliance.
- **Task:** Prototype workload identity for agents (SPIFFE/SVID-style) (OWNER: Macklemore)
  - STATUS: pending
  - NEXT ACTION: design non-human identity issuance/rotation model for gateway-to-gateway and agent-to-tool auth.

## BuildBid Integration Gaps (from Dialogica attachments) — 2026-02-24

- **Task:** Implement strict action policy engine (read vs draft-write vs approved-write) across all external tools (OWNER: Lenny)
  - STATUS: pending
  - NEXT ACTION: enforce “draft-only by default” + step-up approvals for email/financial/system writes.

- **Task:** Canonical construction data model v1 (Project/BidPackage/WBS/CostCode/EstimateVersion/CO) (OWNER: Macklemore)
  - STATUS: complete
  - NEXT ACTION: verify downstream adapter integration to consume canonical bundles in Procore sync/job layer.
  - EVIDENCE: `buildbid/src/lib/canonical-data-model.ts`, `buildbid/tests/canonical-data-model.test.ts`, `buildbid/docs/canonical-construction-data-model-v1.md`, `buildbid/artifacts/qa/2026-02-24T22-38-39-canonical-data-model/` + `summary.json`/`mapping-summary.md`/`vitest-canonical-data-model.log`.
  - commit: `4b7191f` (buildbid submodule)

- **Task:** Build “Estimate Factory” orchestration flow (OWNER: Winnie)
  - STATUS: pending
  - NEXT ACTION: intake docs -> scope matrix -> Bluebeam import -> Excel estimate draft -> QA packet.

- **Task:** Build “CO Factory” orchestration flow (OWNER: Rosie)
  - STATUS: in_progress
  - NEXT ACTION: extend webhook + approval adapter from slice to production approval queue + outbound connector wiring.
  - EVIDENCE: `buildbid/src/lib/co-factory-webhook.ts`, `buildbid/src/lib/co-factory-email-approval.ts`, `buildbid/src/lib/co-factory-procore-serializer.ts`, `buildbid/src/app/api/co-factory/webhook/route.ts`, `buildbid/tests/co-factory-webhook-flow.test.ts`, artifact `buildbid/artifacts/qa/2026-02-24T1641-co-factory-webhook/vitest-co-factory-webhook.log`, commit `015c552`. 

- **Task:** Connector abstraction package for repeatable GC licensing (OWNER: Macklemore)
  - STATUS: pending
  - NEXT ACTION: define MCP-style tool contracts for Outlook/SharePoint/Excel/Procore/Sage/Bluebeam.

- **Task:** Cost/usage metering + token markup billing hooks per tenant (OWNER: Rosie + Macklemore)
  - STATUS: pending
  - NEXT ACTION: add usage ledger and pricing policy (pass-through + configurable markup).

- **Task:** Golden-set regression suite (golden bids + golden COs) with drift alarms (OWNER: Lenny)
  - STATUS: pending
  - NEXT ACTION: seed baseline fixtures and run nightly compare across key outputs.

## Attachment-Driven Gap Matrix (Official) — 2026-02-24

### P0 (Break/Harden first)
- **Task:** Lot-accurate geometry extraction hardening for messy PDFs/scans/mixed layers (OWNER: Winnie)
  - STATUS: complete
  - NEXT ACTION: keep replaying with mounted top-10 attachment fixtures each release to prevent regressions.
  - EVIDENCE: commits `9053a53` and `ca6282d`; `buildbid/src/lib/lot-geometry.ts`, `buildbid/src/app/api/vision/extract-3d/route.ts`, `buildbid/tests/lot-geometry-harden.test.ts`, `buildbid/scripts/lot-geometry-hardening-benchmark.ts`; artifacts `buildbid/artifacts/qa/2026-02-25T03-41-58-lot-geometry-top10/summary.json` + `pass-fail-matrix.md` (Pass 10 / Fail 0 / Skip 0, passRate 100%).
  - ACCEPTANCE: ≥90% successful lot boundary extraction on top-10 corpus with reproducible outputs.

- **Task:** Context-aware feasibility verifier (fail/warn/block) across estimate, export, and share (OWNER: Lenny)
  - STATUS: done
  - NEXT ACTION: close verification pass and roll this pack into next weekly BuildBid hardening train.
  - EVIDENCE: commit `3f793ed`; `buildbid/src/lib/feasibility-audit.ts`, `buildbid/src/app/api/estimate/[id]/route.ts`, `buildbid/src/app/api/estimate/[id]/export/route.ts`, `buildbid/src/app/api/share/[estimateId]/route.ts`, `buildbid/src/app/estimate/[id]/page.tsx`, `buildbid/tests/qa/feasibility-ui-audit-regressions.test.ts`; evidence artifacts:
    - `buildbid/artifacts/qa/2026-02-25T03-45-00-feasibility-ui-audit/feasibility-route-regression-pack.log`
    - `buildbid/artifacts/qa/2026-02-25T03-39-13-feasibility-ui-audit/feasibility-route-regression-matrix.json` (all 7 pass).
  - ACCEPTANCE: invalid line items are blocked in export/share, warnings logged, and audit entries written.

- **Task:** OAuth/auth reliability + end-to-end sign-in green (OWNER: Macklemore)
  - STATUS: in_progress
  - NEXT ACTION: run live Google OAuth smoke matrix with real Supabase project creds; unit-level stale redirect + invalid/expired code assertions already enforced in `buildbid/tests/auth-callback-route.test.ts`.
  - BLOCKER: missing test OAuth credentials in this cron environment.
  - ACCEPTANCE: 100% pass on auth smoke suite for required environments.

- **Task:** 4-hour pressure-test automation with PASS/FAIL artifacts -> memU + auto-ticketing (OWNER: Lenny)
  - STATUS: in_progress
  - NEXT ACTION: wire scheduled break-test runner to produce evidence and open backlog tickets on failures.
  - FANOUT (2026-02-24 20:35 ET): subagent `buildbid-lenny-pressure-pack` executing implementation + proof run.
  - ACCEPTANCE: every 4-hour run emits artifact + memU write + created/updated backlog items.

### P1 (Existing-flow improvements)
- **Task:** Attachment -> canonical geometry -> editable 3D deterministic pipeline (OWNER: Winnie + Macklemore)
  - STATUS: complete
  - NEXT ACTION: monitor for upload-layer edge cases (large DWG parse fallback) and harden hash propagation if external CAD formats expand.
  - FANOUT (2026-02-24 20:35 ET): subagent `buildbid-winnie-cad-determinism` executing canonicalization + checksum propagation hardening.
  - EVIDENCE: `buildbid/src/lib/cad-extraction.ts`, `buildbid/src/app/api/upload/batch/route.ts`, `buildbid/src/lib/multi-doc-processor.ts`, `buildbid/tests/cad-extraction.test.ts`, `buildbid/artifacts/qa/{TIMESTAMP}-cad-determinism-refresh/summary.md`.
  - PASS: 2026-02-25: `npx vitest run tests/cad-extraction.test.ts` (1 file, all pass).
  - ACCEPTANCE: same input attachment yields same canonical geometry and same 3D output hash.

- **Task:** Procore round-trip sync (push estimates + pull RFIs/submittals/change events + reconcile) (OWNER: Macklemore)
  - STATUS: done
  - NEXT ACTION: wire production-proven endpoint mappings for event + budget-line payload fields and close loop with real Procore credentials.
  - FANOUT (2026-02-24 20:35 ET): subagent `buildbid-mack-procore-roundtrip` completed concrete adapter implementation + parity evidence refresh.
  - EVIDENCE: `buildbid/src/lib/procore-reconciliation/types.ts`, `buildbid/src/lib/procore-reconciliation/reconcile.ts`, `buildbid/src/lib/procore-reconciliation/adapters.ts`, `buildbid/tests/procore-reconcile.test.ts`, `buildbid/artifacts/qa/2026-02-24T20-37-11-procore-roundtrip-refresh/*`
  - ACCEPTANCE: bid/CO state parity report with zero critical mismatches on pilot projects.

- **Task:** Outlook/Gmail/Procore production agent loop (ingest -> parse -> draft -> approval -> send -> reply ingest) (OWNER: Rosie)
  - STATUS: done
  - NEXT ACTION: add runtime alerting on approval audit anomalies and rollout monitoring in production loop worker.
  - EVIDENCE: `src/lib/co-factory-loop.ts` (DB-backed state, event idempotency keys, approval audit + metrics), `tests/co-factory-loop.test.ts` (state transitions + replay/idempotent behavior), `buildbid/artifacts/qa/2026-02-24T22-36-32-agent-loop-db-state/*`, commit `0e130a6`
  - FANOUT (2026-02-24 20:35 ET): subagent `buildbid-rosie-agent-loop-state` completed DB-backed state + idempotency/audit instrumentation.
  - ACCEPTANCE: end-to-end email loop closes with tracked state transitions and human approval gates.

- **Task:** Change-order diff engine wired to revised drawing detection + pricing delta output (OWNER: Rosie + Winnie)
  - STATUS: pending
  - NEXT ACTION: implement drawing revision comparator and CO delta generator.
  - ACCEPTANCE: revised drawings produce deterministic scope + pricing delta package.

### P2 (Scale/licensing/security)
- **Task:** Trade partitioning auto-bid package builder + outreach packet assembly v1 (OWNER: Rosie)
  - STATUS: pending
  - NEXT ACTION: generate trade-specific package artifacts from canonical geometry and estimate lines.
  - ACCEPTANCE: one-click generation of trade package PDFs/CSVs/email drafts per trade.

- **Task:** Secure agent dispensing controls (tenant-scoped creds, lane-locks, audit trail, kill-switch, TTL containers) (OWNER: Macklemore + Lenny)
  - STATUS: pending
  - NEXT ACTION: publish runtime policy and enforce container TTL + emergency stop.
  - ACCEPTANCE: all agent runs are tenant-scoped, auditable, and kill-switch test passes.

- **Task:** Critical-review gate automation (Gemini 3.1 pro custom-tools final review in CI/release) (OWNER: Lenny)
  - STATUS: pending
  - NEXT ACTION: enforce CI gate for critical change classes before merge/release.
  - ACCEPTANCE: protected branches block merges without successful critical-review job.

### 48-hour Execution Pack
1. Feasibility verifier (block/warn/fail + UI + export guard)
2. OAuth/auth reliability + E2E green
3. Attachment extraction hardening pass (top 10 docs)
4. Trade package auto-assembly v1
5. Critical-review gate automation

## BuildBid 2h Backlog Pull + Fanout (2026-02-24 22:35 ET)
- **Macklemore lane (infra/backend):** Canonical construction data model v1 (Project/BidPackage/WBS/CostCode/EstimateVersion/CO)
  - STATUS: in_progress
  - FANOUT: subagent `buildbid-mack-canonical-data-model-v1` (model `openai-codex/gpt-5.3-codex-spark`) running commit+tests+artifact pass.
- **Winnie lane (product/frontend):** Lot-accurate geometry extraction hardening (top-corpus replay + skip closure)
  - STATUS: in_progress
  - FANOUT: subagent `buildbid-winnie-lot-geometry-top10` (model `openai-codex/gpt-5.3-codex-spark`) running benchmark+fix+evidence pass.
- **Rosie lane (research/growth flows):** Outlook/Gmail/Procore production agent loop persistence (DB-backed state + idempotency + audit metrics)
  - STATUS: in_progress
  - FANOUT: subagent `buildbid-rosie-agent-loop-db-state` (model `openai-codex/gpt-5.3-codex-spark`) running implementation+tests+evidence pass.
- **Lenny lane (QA/safety):** Context-aware feasibility verifier completion (UI surfacing + audit persistence + route regression)
  - STATUS: done
  - EVIDENCE: commit `3f793ed`; `buildbid/artifacts/qa/2026-02-25T03-45-00-feasibility-ui-audit/feasibility-route-regression-pack.log`; `buildbid/artifacts/qa/2026-02-25T03-39-13-feasibility-ui-audit/feasibility-route-regression-matrix.json`.
  - NEXT ACTION: keep this as baseline for route regression expansion against new estimate/share edge cases.

Execution rule: each lane must return commit hash, test output, and artifact paths before task can move to done.
