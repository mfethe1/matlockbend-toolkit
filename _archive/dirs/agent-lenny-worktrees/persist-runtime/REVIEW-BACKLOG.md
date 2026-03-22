# BuildBid Review Backlog
Generated: 2026-03-01 | Last updated: 2026-03-05 09:06 America/Indianapolis

Metadata format for open items: `| priority=<P0|P1|P2> | owner=@<name> | due_sprint=<SPRINT-1|SPRINT-2|BACKLOG> | last_updated=<ISO-8601|needs-metadata>`


<!-- upload-watchdog:start -->
## 🔁 Upload Regression Watchdog
- [x] Hourly upload watchdog latest run (passive mode): overall=N/A, small-file success=n/a | priority=P0 | owner=@qa | due_sprint=SPRINT-1 | last_updated=2026-03-06T13:43:53.965Z
- Run command: `npm run watchdog:upload` (set `UPLOAD_WATCHDOG_LIVE=1` for live checks).
- Report: `reports/upload-watchdog/latest.md`
- Triage: `docs/runbooks/upload-watchdog-triage.md`
<!-- upload-watchdog:end -->

## 🆕 PASS 1 (2026-03-06 17:08 America/Indianapolis) — MULTI-VIEW BACKLOG DISCOVERY
- [x] Require authentication on `/api/rfi/generate` and `/api/voice-estimate` to block anonymous premium-model usage (`src/app/api/rfi/generate/route.ts`, `src/app/api/voice-estimate/route.ts`, `tests/api/rfi-generate-voice-auth.test.ts`) | priority=P0 | owner=@backend | due_sprint=SPRINT-1 | last_updated=2026-03-06T22:08:00Z
  - Acceptance: unauthenticated POST returns 401 for both endpoints; authenticated RFI generation still succeeds; regression tests cover both unauthorized paths.
  - Next: add shared per-user/org rate limiting to these two routes.
- [ ] Enforce auth + quota/rate-limit on remaining high-cost 3D endpoints (`/api/3d/generate-model`, `/api/3d/image-to-model`, `/api/3d/quantities`) | priority=P0 | owner=@backend | due_sprint=SPRINT-1 | last_updated=2026-03-06T22:08:00Z
  - Acceptance: unauthenticated callers receive 401 and burst traffic receives 429 with retry-after; tests cover allow/deny paths for all three endpoints.
  - Next: apply shared middleware used by `/api/3d/generate` and add API test matrix for all paid 3D routes.
- [ ] Replace non-deterministic RFI identifier generation with DB-backed unique sequence to eliminate collision risk (`src/app/api/rfi/generate/route.ts`) | priority=P1 | owner=@backend | due_sprint=SPRINT-2 | last_updated=2026-03-06T22:08:00Z
  - Acceptance: each generated RFI ID is globally unique per tenant/project and monotonic in audit logs.
  - Next: create `rfi_sequence`/`rfis` persistence table and issue IDs transactionally.
- [ ] Add idempotency keys + duplicate suppression for `POST /api/voice-estimate` retries to prevent duplicate estimates from client/network retries | priority=P1 | owner=@backend | due_sprint=SPRINT-2 | last_updated=2026-03-06T22:08:00Z
  - Acceptance: repeated request with same idempotency key returns original estimate ID without creating duplicates.
  - Next: extend API contract with optional `idempotencyKey` and add unique index + replay-safe response path.
- [ ] Introduce CI secret-scanning gate (gitleaks/trufflehog) on PRs and main to prevent credential leakage regressions | priority=P1 | owner=@devops | due_sprint=SPRINT-2 | last_updated=2026-03-06T22:08:00Z
  - Acceptance: pipeline fails on newly introduced secrets and provides actionable file/line output.
  - Next: add workflow job + baseline allowlist and document local pre-commit hook.
- [ ] Add latency + failure SLO telemetry for 3D generation and RFI/voice endpoints (p95 latency, timeout rate, provider failure rate) | priority=P2 | owner=@platform | due_sprint=BACKLOG | last_updated=2026-03-06T22:08:00Z
  - Acceptance: dashboard tracks endpoint p95 and error budget; alerts fire on sustained provider failures/timeouts.
  - Next: instrument structured metrics in route handlers and export to existing reporting pipeline.

## 🆕 PASS 1 (2026-03-06 10:58 America/Indianapolis) — QUICKBOOKS PROJECT TRACKING BLUEPRINT
- [ ] Implement QuickBooks OAuth + token lifecycle service (`/api/integrations/quickbooks/connect`, callback, refresh/revoke workers) | priority=P0 | owner=@backend | due_sprint=SPRINT-1 | last_updated=2026-03-06T15:58:00Z
  - Acceptance: successful QBO connect/disconnect flow; encrypted token storage; invalid token path prompts reconnect without data corruption.
  - Next: add realm-level connection health endpoint + integration status card.
- [ ] Build normalized financial ingestion pipeline (Vendor/Bill/Purchase/TimeActivity + raw payload ledger + incremental cursor sync) | priority=P0 | owner=@backend | due_sprint=SPRINT-1 | last_updated=2026-03-06T15:58:00Z
  - Acceptance: scheduled + on-demand sync imports entities idempotently with dedupe keys and replay-safe updates.
  - Next: create `qbo_transactions_raw`, `project_actual_cost_lines`, and `integration_event_queue` migrations.
- [ ] Ship webhook ingest + retry/DLQ framework for QBO change events (`Vendor`, `Bill`, `Purchase`, `TimeActivity`, `Customer`, `Item`) | priority=P1 | owner=@backend | due_sprint=SPRINT-1 | last_updated=2026-03-06T15:58:00Z
  - Acceptance: signed webhook validation, event queueing, exponential backoff retries, and DLQ dashboard entries for failed events.
  - Next: add dedupe fingerprint (`realm_id+entity+entity_id+operation+event_time`) and replay guard.
- [ ] Deliver reconciliation engine v1 (estimate↔actual auto-match tiers + exception queue + variance rollups) | priority=P0 | owner=@backend | due_sprint=SPRINT-2 | last_updated=2026-03-06T15:58:00Z
  - Acceptance: deterministic and rule-based matching computes project/cost-code variance; unmatched lines surfaced in review queue.
  - Next: persist confidence scores and “learn rule from manual fix” workflow.
- [ ] Launch Financials UX flow: Connect QBO, Link Project, Variance Dashboard with alert chips and drill-down traceability | priority=P0 | owner=@frontend | due_sprint=SPRINT-2 | last_updated=2026-03-06T15:58:00Z
  - Acceptance: PM can connect QBO, map project/cost codes, run sync, and inspect variance by cost code/line item in one session.
  - Next: add empty/loading/error states and a “last synced + stale data” indicator.
- [ ] Security/compliance hardening for integration data plane (scope minimization, encrypted secrets, tenant isolation, audit logs) | priority=P1 | owner=@security | due_sprint=SPRINT-2 | last_updated=2026-03-06T15:58:00Z
  - Acceptance: integration passes security checklist with verified webhook signatures, redacted logs, and role-gated financial views.
  - Next: run threat model on webhook endpoint and token refresh worker.

## 🚨 REGRESSIONS (Found Pass 2)
- [ ] Auth callback flow + protected routes redirect failing (Invalid grant error in auth/callback) | priority=P0 | owner=@unassigned | due_sprint=SPRINT-1 | last_updated=2026-03-03T18:15:00Z
- [x] Share view contractor/customer toggles fixed in UI tests (`tests/e2e/ui/06-share-export.spec.ts`) | priority=P1 | owner=@qa | due_sprint=SPRINT-1 | last_updated=2026-03-05T02:24:00Z
- [x] Dashboard/auth e2e parity validated in local dev runtime (`tests/e2e/03-protected-routes.spec.ts` now passes including authenticated `/login` redirect under `E2E_BASE_URL=http://localhost:3001`) | priority=P1 | owner=@qa | due_sprint=SPRINT-1 | last_updated=2026-03-05T13:05:00Z
- [ ] Route link integrity still flaky on `/demo` (first attempt timeout; retry passes) in wide UI route sweep (`tests/e2e/ui/00-route-link-integrity.spec.ts`) | priority=P2 | owner=@qa | due_sprint=SPRINT-1 | last_updated=2026-03-05T13:05:00Z

## 🆕 PASS 1 (2026-03-06 09:03 America/Indianapolis) — NEW ITEMS ONLY
- [x] Require authentication on `/api/rfi` and `/api/rfi-draft` to prevent anonymous abuse of RFI generation (`src/app/api/rfi/route.ts`, `src/app/api/rfi-draft/route.ts`, `tests/api/rfi-auth.test.ts`) | priority=P0 | owner=@backend | due_sprint=SPRINT-1 | last_updated=2026-03-06T14:08:00Z
  - Acceptance: unauthenticated POST returns 401 on both routes; authenticated requests still succeed; regression tests cover both unauthorized paths + authenticated draft generation.
  - Next: apply same auth/rate-limit policy to `/api/rfi/generate` and `/api/voice-estimate`.
- [ ] Prevent silent subcontractor bid overwrite in ITB submission flow (`src/app/api/itb/submissions/route.ts`, `src/app/itb/[token]/page.tsx`) | priority=P0 | owner=@frontend | due_sprint=SPRINT-1 | last_updated=2026-03-06T14:08:00Z
  - Acceptance: existing submission is visible in UI; resubmission requires explicit confirm; revision history preserved instead of destructive overwrite.
  - Next: split submission API into `create` vs `revise` contract and add submission-history table.
- [ ] Track ITB invite open lifecycle (`opened_at`, `last_opened_at`, state transition `sent→opened`) (`src/app/api/itb/invites/[token]/route.ts`, `supabase/migrations/20260305124000_itb_workflow_baseline.sql`) | priority=P1 | owner=@backend | due_sprint=SPRINT-2 | last_updated=2026-03-06T14:08:00Z
  - Acceptance: first token view marks invite opened; subsequent opens update last_opened_at without clobbering responded state; dashboard filters by sent/opened/responded/expired.
  - Next: add migration columns + atomic update in invite GET route.
- [ ] Eliminate duplicate Vitest execution in `test:full` (integration/security currently rerun after `test:unit`) (`package.json`, `vitest.config.ts`) | priority=P1 | owner=@qa | due_sprint=SPRINT-1 | last_updated=2026-03-06T14:08:00Z
  - Acceptance: each test file runs exactly once in `npm run test:full`; CI test duration reduced ≥30% with unchanged pass/fail fidelity.
  - Next: split Vitest projects or update include globs so `test:unit` excludes integration/security folders.
- [ ] Parallelize CI jobs (lint/typecheck/tests/build) for faster feedback (`.github/workflows/ci.yml`) | priority=P2 | owner=@devops | due_sprint=BACKLOG | last_updated=2026-03-06T14:08:00Z
  - Acceptance: independent jobs run in parallel; first failure surfaces earlier; build still blocked on test success.
  - Next: break `lint-test-build` into DAG jobs and add workflow timing comparison.

## 🆕 PASS 1 (2026-03-05 09:05 America/Indianapolis) — NEW ITEMS ONLY
- [x] Require authentication for `POST /api/market-data` to prevent anonymous expensive scrape/init triggers (`src/app/api/market-data/route.ts`, `tests/api/market-data-route.test.ts`) | priority=P1 | owner=@backend | due_sprint=SPRINT-1 | last_updated=2026-03-05T14:05:00Z
  - Acceptance: unauthenticated POST returns 401; authenticated POST continues to initialize/scrape path; route test coverage added.
  - Next: add org/user-based rate limiting and admin-only guard for scrape mode using `firecrawlApiKey`.
- [x] Enforce estimate ownership on `POST /api/share/[estimateId]` so non-owners cannot mint share tokens (`src/app/api/share/[estimateId]/route.ts`, `tests/api/share-route-auth.test.ts`) | priority=P0 | owner=@backend | due_sprint=SPRINT-1 | last_updated=2026-03-05T14:06:00Z
  - Acceptance: non-owner receives 404; owner can still generate tokenized share link; route-level ownership test coverage added.
  - Next: add explicit token rotation contract (`rotate=true`) + audit log for issuance/revocation events.
- [ ] Add auth + rate limiting for `/api/3d/generate` to block anonymous high-cost model generation abuse | priority=P1 | owner=@backend | due_sprint=SPRINT-1 | last_updated=2026-03-05T14:06:00Z
  - Acceptance: unauthenticated POST returns 401; per-user/org quota + retry-after on burst; tests cover 401 + 429 paths.
  - Next: reuse shared limiter middleware pattern planned for upload/vision and apply to 3D endpoints.
- [ ] Lock down `/api/init` (currently public DB readiness probe with error detail leakage) | priority=P2 | owner=@backend | due_sprint=SPRINT-2 | last_updated=2026-03-05T14:05:00Z
  - Acceptance: route requires admin/auth context or disabled in production; no raw DB error details in response body.
  - Next: gate with auth role check and return sanitized health payload.

## ✅ CAMPAIGN GATE REGRESSION VERIFICATION (2026-03-05 08:05 America/Indianapolis)
- [x] Auth callback matrix: `npm run test:smoke` (`tests/auth-callback-matrix.test.ts`) — 4/4 pass.
- [x] Protected routes + dashboard/projects navigation + demo route integrity sweep: `E2E_BASE_URL=http://localhost:3001 npx playwright test tests/e2e/03-protected-routes.spec.ts tests/e2e/04-demo-dashboard.spec.ts tests/e2e/08-project-dashboard-navigation.spec.ts tests/e2e/ui/03-dashboard-projects.spec.ts tests/e2e/ui/06-share-export.spec.ts tests/e2e/ui/00-route-link-integrity.spec.ts --workers=1` — 39 passed, 1 flaky (`/demo` timeout on first attempt, passed on retry).
- [x] Share view toggles: `tests/e2e/ui/06-share-export.spec.ts` included above — 6/6 pass.
- [x] Upload path sanity (synthetic 112MB scenario): `tests/upload-policy.test.ts` expanded to validate 112MB > direct-upload threshold (50MB) and <= max direct upload (500MB); suite now 4/4 pass.
- [ ] Campaign gate status: **PASS with 1 known flaky** (non-blocking retry pass on `/demo`, needs stabilization).

## ✅ PASS 2 VERIFICATION (2026-03-04 21:24 America/Indianapolis)
- [x] `f9e8e6f` upload ownership guard verified implemented (`src/app/api/upload/route.ts`, `src/lib/upload-policy.ts`) and covered by `tests/upload-policy.test.ts` (2/2 pass) | priority=P0 | owner=@backend | due_sprint=SPRINT-1 | last_updated=2026-03-05T02:24:00Z
- [x] `a56a683` estimate access control verified on markup/export/proposal routes via `requireEstimateAccess` + `tests/security/estimate-auth.test.ts` (4/4 pass) | priority=P0 | owner=@backend | due_sprint=SPRINT-1 | last_updated=2026-03-05T02:24:00Z
- [x] `bbee224` CI hermetic config verified in `.github/workflows/ci.yml` (`npm run test:full`; live suites gated behind `RUN_LIVE_TESTS=1`) | priority=P1 | owner=@qa | due_sprint=SPRINT-1 | last_updated=2026-03-05T02:24:00Z
- [x] UI regression suite stabilized for share/export + dashboard redirect param compatibility (`tests/e2e/ui/06-share-export.spec.ts`, `tests/e2e/ui/03-dashboard-projects.spec.ts`) — rerun: 8/8 pass | priority=P1 | owner=@qa | due_sprint=SPRINT-1 | last_updated=2026-03-05T02:24:00Z
- [x] Authenticated-login redirect e2e parity restored in dev runtime (`tests/e2e/03-protected-routes.spec.ts`) | priority=P1 | owner=@qa | due_sprint=SPRINT-1 | last_updated=2026-03-05T13:05:00Z
  - Evidence: 2026-03-05 targeted Playwright sweep shows `03-protected-routes › /login with authenticated user → redirects to /dashboard` passing under `E2E_BASE_URL=http://localhost:3001`.
  - Next: keep this check in campaign gate sweep to catch environment regressions.

## 🆕 PASS 1 (2026-03-04 17:00 America/Indianapolis) — NEW ITEMS ONLY
- [ ] Enforce MIME allowlist + content-type verification on upload/presign paths (block executable/polyglot uploads) | priority=P1 | owner=@backend | due_sprint=SPRINT-1 | last_updated=2026-03-04T22:05:00Z
  - Acceptance: `/api/upload/presign` accepts only approved doc/image MIME types; `/api/upload` re-validates fetched object MIME/magic bytes before extraction; disallowed files return 415.
  - Next: add centralized `isAllowedUploadType()` + byte-signature check and tests for reject/accept matrix.
- [x] Remove raw user email/file-name PII from upload logs and replace with structured redacted telemetry | priority=P1 | owner=@backend | due_sprint=SPRINT-1 | last_updated=2026-03-05T12:45:00Z
  - Acceptance: upload route logs use userId/uploadId only (no personal emails); error logs redact file names where not required; regression test/snapshot for logger payload.
  - Next: swap `console.log` statements in upload pipeline for `logUploadEvent`/structured logger with redaction helpers.
- [ ] Add per-user/org request throttling on high-cost AI endpoints (`/api/upload`, `/api/upload/batch`, `/api/vision/*`) | priority=P1 | owner=@backend | due_sprint=SPRINT-2 | last_updated=2026-03-04T22:05:00Z
  - Acceptance: burst + sustained limits enforced with 429 responses and retry-after; limits keyed by org/user; abuse test covers parallel request storm.
  - Next: implement shared limiter middleware and apply to upload/vision routes.

## 🆕 PASS 1 (2026-03-04 09:04 America/Indianapolis) — NEW ITEMS ONLY
- [x] Secure `/api/agent/jobs` read path against cross-tenant job ID probing (`src/app/api/agent/jobs/route.ts` now enforces auth + owner check; cross-tenant probes return 404) + API coverage in `tests/api/agent-jobs-route.test.ts` | priority=P0 | owner=@backend | due_sprint=SPRINT-1 | last_updated=2026-03-05T12:45:00Z
  - Acceptance: GET requires auth and tenant ownership filters (`userId/orgId`), unauthorized probes return 403/404, coverage in API tests.
  - Next: add auth middleware and ownership filter in route and queue fetch.
- [x] Protect `/api/admin/upload-metrics` from anonymous PII/ops leakage | priority=P1 | owner=@backend | due_sprint=SPRINT-1 | last_updated=2026-03-05T12:45:00Z
  - Acceptance: admin-only access, non-admin denied; raw `user_email` removed/redacted from payload; access-control test added.
  - Next: add role gate + sanitize `recent` records.
- [x] Require auth + estimate ownership in `/api/bid-outcome` write/read flows (`src/app/api/bid-outcome/route.ts`: POST now enforces owner check, GET requires auth + tenant-scoped reads; `scope=all` is admin-only) with tamper coverage in `tests/security/bid-outcome-auth.test.ts` | priority=P1 | owner=@backend | due_sprint=SPRINT-1 | last_updated=2026-03-05T12:41:00Z
  - Acceptance: only owner can write an outcome for estimate; GET scoped to caller tenant (or admin-only aggregate); tamper tests added.
  - Next: use server-session auth and ownership join before upsert/select.
- [ ] Add enqueue idempotency key contract for `/api/agent/jobs` retries | priority=P1 | owner=@backend | due_sprint=SPRINT-2 | last_updated=2026-03-04T14:12:00Z
  - Acceptance: repeated POST with same key returns original job id; unique DB index enforces dedupe under retry storms.
  - Next: extend API payload with `idempotencyKey` + create unique index + upsert-return path.

## 🆕 PASS 1 (2026-03-03 17:00 America/Indianapolis) — NEW ITEMS ONLY
- [x] Server-enforced `allowed_view` on share tokens to prevent query-param escalation (sub links cannot force contractor view) (`supabase/migrations/20260305124000_share_allowed_view.sql`, `src/lib/auth-utils.ts`, `src/app/share/[id]/page.tsx`, `src/app/api/estimate/[id]/route.ts`, `src/app/api/estimate/[id]/export/route.ts`, `tests/api/share-allowed-view-enforcement.test.ts`, `tests/e2e/replay/sub-journey.spec.ts`) | priority=P0 | owner=@backend | due_sprint=SPRINT-1 | last_updated=2026-03-05T17:40:00Z
  - Acceptance: share links now persist `allowed_view`; `/api/estimate/[id]` blocks forced escalation and sanitizes subcontractor payloads; `/api/estimate/[id]/export` enforces requested view via share token constraints; e2e replay covers forced `?view=contractor` on sub token path.
  - Evidence: `npm run test -- tests/api/share-allowed-view-enforcement.test.ts tests/security/estimate-auth.test.ts tests/e2e/replay/sub-journey.spec.ts` and `npm run build`.
- [x] Persisted approval workflow for estimates (not client-only state) with approver/time/reason audit trail | priority=P0 | owner=@backend | due_sprint=SPRINT-1 | last_updated=2026-03-05T17:49:00Z
  - Done: added `estimate_approvals` persistence + `/api/estimate/[id]/approval` GET/POST, enforce approval guard on finalize and export/proposal routes, minimal UI approval state/timeline surfaced on estimate page.
- [x] Immutable line-item change event ledger (append-only audit log) | priority=P0 | owner=@backend | due_sprint=SPRINT-1 | last_updated=2026-03-05T17:49:00Z
  - Done: added `estimate_change_events` table with update/delete blocking triggers and write-through hooks for estimate line item + markup mutations.
  - Acceptance: each line item/markup mutation records actor+old/new+timestamp+reason; timeline exportable.
  - Next: add `estimate_change_events` and write-through hooks in estimate API.
- [ ] Make agent job claim atomic to prevent duplicate worker execution under concurrency | priority=P1 | owner=@backend | due_sprint=SPRINT-1 | last_updated=2026-03-03T22:03:12Z
  - Acceptance: DB-level claim (`FOR UPDATE SKIP LOCKED` or RPC), parallel-worker test verifies exactly-once claim.
  - Next: implement atomic claim RPC and integration test.
- [x] Require auth/tenant context for `/api/agent/jobs` (removed non-demo `demo-user` fallback; POST/GET now 401 when unauthenticated) with auth/cross-tenant tests in `tests/api/agent-jobs-route.test.ts` | priority=P1 | owner=@backend | due_sprint=SPRINT-1 | last_updated=2026-03-05T12:45:00Z
  - Acceptance: anonymous enqueue rejected and audited; org derived from authenticated identity only.
  - Next: remove fallback identity and add auth middleware checks.
- [ ] Add bid award decision packet (winner rationale + exclusions + snapshot evidence) | priority=P1 | owner=@pm | due_sprint=SPRINT-2 | last_updated=2026-03-03T22:03:12Z
  - Acceptance: award requires structured rationale; stores comparison snapshot and approver identity; exportable packet.
  - Next: define `bid_awards` schema + UI flow.
- [ ] Per-trade scoped subcontractor share links (no full-project spillover) | priority=P1 | owner=@frontend | due_sprint=SPRINT-2 | last_updated=2026-03-03T22:03:12Z
  - Acceptance: sub link only exposes assigned division lines/docs; e2e proves division isolation.
  - Next: extend invite payload with scoped token + trade filter.
- [ ] CI default must be hermetic: live network suites run only via explicit `RUN_LIVE_TESTS=1` | priority=P1 | owner=@qa | due_sprint=SPRINT-1 | last_updated=2026-03-03T22:03:12Z
  - Acceptance: default `npm test` has zero dependency on buildbid.app/prod Supabase; live suites moved to opt-in job/script.
  - Next: DONE in this pass for three suites; wire CI workflow follow-up.
- [ ] Replace fixed sleeps in core Playwright specs with condition-based waits | priority=P2 | owner=@qa | due_sprint=BACKLOG | last_updated=2026-03-03T22:03:12Z
  - Acceptance: remove `waitForTimeout` in core e2e; reduce median runtime and flakes.
  - Next: refactor `05-pipeline-api.spec.ts` + `06-demo-readiness.spec.ts` waits.
- [ ] Add workflow concurrency cancellation (`cancel-in-progress`) for stale PR runs | priority=P2 | owner=@devops | due_sprint=BACKLOG | last_updated=2026-03-03T22:03:12Z
  - Acceptance: older branch runs auto-cancel on new push.
  - Next: update `.github/workflows/ci.yml` concurrency block.

## ✅ COMPLETED
- [x] Estimate mutation/read surface secured on markup/export/proposal (`a56a683`)
- [x] Stripe webhook credit fulfillment idempotent + atomic (`e79c21e`)
- [x] Direct-upload ownership guard in `/api/upload` (block foreign R2 keys; validate `userId/uploadId` prefix) + unit tests (`f9e8e6f`)
- [x] CI hermetic default: gated live integration/security suites behind `RUN_LIVE_TESTS=1`; added `test:live` script + workflow now runs `test:full` (`bbee224`)
- [x] `/dashboard/projects` 404 — FIXED (`48df5ce`)
- [x] Security: IDOR on estimate API — FIXED (`229caa9`)
- [x] Security: adminDb ownership on 3D scene — FIXED (`229caa9`)
- [x] Security: RLS share_tokens tightened (`229caa9`)
- [x] Footer dead links removed (`229caa9`)
- [x] Agent wiring: memory + learning + proactive + BLS + sandbox into core.ts (`57d38e3`)
- [x] E2E test suite: 7 new Playwright UI specs, 106 tests total (`2c227d9`)
- [x] 3D improvement plan written (`reviews/3d-improvement-plan.md`)
- [x] 4 perspective reviews completed (GC, Sub, Agentic, Developer)

## SPRINT 1 (Now → +2hr) — 2026-03-01 21:30 EST
### Objectives
- [ ] Share-token propagation fix (new RLS requires x-share-token header in anonymous share views) | priority=P1 | owner=@unassigned | due_sprint=SPRINT-1 | last_updated=needs-metadata
- [ ] Implement 3D quick wins: parametric Three.js primitives mapped to line items (from 3d-improvement-plan.md) | priority=P1 | owner=@unassigned | due_sprint=SPRINT-1 | last_updated=needs-metadata
- [ ] Sub-contractor share view (third view mode hiding GC internal pricing) | priority=P1 | owner=@unassigned | due_sprint=SPRINT-1 | last_updated=needs-metadata
- [ ] Fix skipped Playwright tests — make them runnable with proper mocking/auth | priority=P1 | owner=@unassigned | due_sprint=SPRINT-1 | last_updated=needs-metadata

## SPRINT 2 (+2hr) — Target 2026-03-01 23:30 EST
### Objectives (tentative, refined at sprint boundary)
- [ ] Assembly-based line items (labor/material split in LineItem type) | priority=P2 | owner=@unassigned | due_sprint=SPRINT-2 | last_updated=needs-metadata
- [ ] 3D QA validation agent (compare model vs estimate data) | priority=P2 | owner=@unassigned | due_sprint=SPRINT-2 | last_updated=needs-metadata
- [ ] Fill hollow worker stubs (Hephaestus tools, empty job handlers) | priority=P2 | owner=@unassigned | due_sprint=SPRINT-2 | last_updated=needs-metadata
- [x] ITB workflow design + initial schema | priority=P2 | owner=@backend | due_sprint=SPRINT-2 | last_updated=2026-03-05T12:40:00Z
  - Done: migration `20260305124000_itb_workflow_baseline.sql` with `itb_invites` + `itb_bid_submissions` and RLS.
  - Follow-up: invite expiry/reminder cadence.

## P1 — Feature Gaps (Backlog)
- [x] Sub-contractor ITB workflow (bid packages, submission, leveling) | priority=P1 | owner=@backend | due_sprint=BACKLOG | last_updated=2026-03-05T12:40:00Z
  - Done: `/api/itb/invites`, `/api/itb/invites/[token]`, `/api/itb/submissions`, and `/itb/[token]` baseline UI.
  - Follow-up: email delivery + signed invite links.
- [ ] Assembly-based line items (labor/material split vs flat unitCost) | priority=P1 | owner=@unassigned | due_sprint=BACKLOG | last_updated=needs-metadata
- [ ] Trade-specific 3D layers (MEP isolation) | priority=P1 | owner=@unassigned | due_sprint=BACKLOG | last_updated=needs-metadata
- [x] Bid leveling / side-by-side sub comparison for GCs | priority=P1 | owner=@frontend | due_sprint=BACKLOG | last_updated=2026-03-05T12:40:00Z
  - Done: `/dashboard/itb-comparison` minimal side-by-side comparison table + dashboard nav link.
  - Follow-up: apples-to-apples normalization and award decision packet export.
- [ ] "World Model" tab — not found in code, verify on live deploy | priority=P1 | owner=@unassigned | due_sprint=BACKLOG | last_updated=needs-metadata

## P2 — Code Quality (Backlog)
- [ ] Delete legacy /api/chat duplicate | priority=P2 | owner=@unassigned | due_sprint=BACKLOG | last_updated=needs-metadata
- [ ] Consolidate /api/agent/route.ts and /api/agent/chat/route.ts | priority=P2 | owner=@unassigned | due_sprint=BACKLOG | last_updated=needs-metadata
- [ ] Bundle size optimization | priority=P2 | owner=@unassigned | due_sprint=BACKLOG | last_updated=needs-metadata
- [ ] Middleware scope tightening | priority=P2 | owner=@unassigned | due_sprint=BACKLOG | last_updated=needs-metadata

## Pipeline
- 2-hour sprint cadence with PM review at each boundary
- Full review pipeline every 4 days
- Model routing: orchestrators=gemini/opus, coding=codex, research=gemini, specific=sonnet

## Verification Run — 2026-03-05 12:50 ET (post interview-fix)
- **Head checked:** `e6fe8633a4d65ef0e8d37306928e5ea8a564acb2` (origin/main)
- **Pre-run baseline observed:** `286ae989a6c6cbbed4eb3406a9e90742d13ffbb8`
- **Result:** ⚠️ **PARTIAL PASS / NOT LAUNCH-CLEAR**

### Suites executed
- ✅ `npm run test:security`
- ✅ `npm run test:unit`
- ✅ `npm run test:integration`
- ✅ Interview/auth-adjacent live UI check: `E2E_BASE_URL=https://buildbid.app npx playwright test tests/e2e/ui/02-auth-flow.spec.ts`
- ❌ Interview/replay e2e key flows: `tests/e2e/replay/gc-journey.spec.ts` + `tests/e2e/replay/sub-journey.spec.ts` (local webServer instability + failing expectations)
- ❌ `npm run gate:launch` overall (details below)

### Small regression patch applied (single pass)
- `tests/e2e/ui/02-auth-flow.spec.ts`
  - sign-up control assertion updated from button → link
  - redirect assertion now accepts `redirectTo` **or** `next` query param
- `scripts/launch_readiness_gate.ts`
  - fixed stale test path `tests/auth/callback-regression.spec.ts` → `tests/e2e/auth/callback-regression.spec.ts`
- `tests/e2e/replay/sub-journey.spec.ts`
  - mocked response now includes `allowedView/effectiveView="subcontractor"` in second flow

### Gate report (latest)
- Report file: `reports/launch-readiness/latest.md`
- Current gate status: **FAIL**
  - `Typecheck sanity`: transient fail in gate run due missing `.next/types` artifacts (manual rerun `npx tsc --noEmit` passes now)
  - `Targeted security route checks`: **PASS** after patch
  - `Targeted E2E/UI smoke`: **FAIL** on `/demo` route-integrity assertion

### GitHub + deploy health
- GitHub Actions (main): latest completed CI run visible is for older sha `9baae7ae...` and is **success**.
- No completed CI run found yet for current head `e6fe863...`.
- Live checks (`https://buildbid.app`, `/login`, `/demo-enterprise`) return HTTP 200 and render expected content.

### Remaining blockers / risks
1. **Launch gate not green** (`npm run gate:launch` fails).
2. **Replay interview-related e2e flows not stable/pass** in current environment.
3. **Main CI status for current head `e6fe863...` not yet complete/visible**.
4. `/demo` route-integrity test still failing in gate smoke run (needs route or assertion correction).
