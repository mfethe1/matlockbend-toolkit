# ERRORS.md

Recurring error patterns and fixes.

## Entry template
- Date:
- Error signature:
- Trigger path:
- Root cause:
- Fix:
- Prevention check:
- [CONFIDENCE: high|medium|low]
- [SUPERSEDES: <entry-id-or-null>]
- [EXPIRES: <date-or-null>]

## 2026-02-28 Tier1 Nightly Integration Tests

### memU API /delete-by-prefix (CRITICAL)
- Date: 2026-02-28
- Error signature: `404 Not Found` for POST `/delete-by-prefix`
- Trigger path: `tests/test-memu-hardening.sh`
- Root cause: Endpoint `/delete-by-prefix` is missing from the deployed memU service (railway: api-production-86f5).
- Fix: Implement or deploy the missing endpoint in the memU service.
- Prevention check: Add this test to the deployment pipeline (blocking).
- [CONFIDENCE: high]
- [SUPERSEDES: null]
- [EXPIRES: null]

### Massive API options snapshot (403 Forbidden)
- Date: 2026-02-28
- Error signature: `403 Forbidden` / `NOT_AUTHORIZED` for `massive:v3/snapshot/options/SPY`
- Trigger path: `api_connectivity_smoketest.mjs`
- Root cause: API key lacks permission or subscription plan is insufficient.
- Fix: Upgrade plan or check permissions for the API key.
- Prevention check: Monitor API usage and plan limits.
- [CONFIDENCE: high]
- [SUPERSEDES: null]
- [EXPIRES: null]

### Unusual Whales market tide (404 Not Found)
- Date: 2026-02-28
- Error signature: `404 Not Found` for `unusualwhales:market/tide`
- Trigger path: `api_connectivity_smoketest.mjs`
- Root cause: Endpoint URL changed or removed.
- Fix: Update `api_connectivity_smoketest.mjs` with the correct endpoint.
- Prevention check: Verify API documentation for changes.
- [CONFIDENCE: high]
- [SUPERSEDES: null]
- [EXPIRES: null]

## 2026-02-27 Tier1 Nightly Failures

### bidcraft agent-api.test.ts — ECONNREFUSED (12 failures)
- Date: 2026-02-27
- Error signature: `ECONNREFUSED ::1:3000` / `127.0.0.1:3000`
- Trigger path: `npx vitest run` (bidcraft, nightly CI without dev server)
- Root cause: agent-api.test.ts hits live localhost:3000 endpoints; no server running in nightly context.
- Fix: Either skip these in nightly (mark as `integration-live`) or add a `beforeAll` that starts the server.
- Prevention check: Tag live-server tests separately from unit/offline integration tests.
- [CONFIDENCE: high]
- [SUPERSEDES: null]
- [EXPIRES: null]

### fumemory agent_events_consumer — acked_count assertion mismatch
- Date: 2026-02-27
- Error signature: `assert consumer.metrics.acked_count == 0` → actual 1
- Trigger path: `pytest tests/test_agent_events_consumer.py::test_agent_events_consumer_failure_increments_failure_rate`
- Root cause: Consumer acks first event before failure injection takes effect. Test expects 0 acks but consumer behavior changed (or test was always racy).
- Fix: Update test assertion to expect 1 acked event, OR fix consumer to not ack before confirming success.
- Prevention check: Review consumer ack-before-process pattern; add regression guard.
- [CONFIDENCE: medium]
- [SUPERSEDES: null]
- [EXPIRES: null]

## 2026-02-27 Security Review Council

### SECRETS.md plaintext credential exposure (CRITICAL)
- Date: 2026-02-27
- Error signature: Anthropic API key + Schwab App Key/Secret stored in plaintext in workspace SECRETS.md
- Trigger path: `grep -r "sk-\|ghp_" workspace/*.md`
- Root cause: Credentials written directly to markdown file instead of env vars/secret store
- Fix: Redacted in-file 2026-02-27. Keys MUST be rotated by Michael (Anthropic console + Schwab developer portal).
- Prevention check: Add pre-commit hook or cron scan for `sk-ant|ghp_|AKIA` patterns in workspace files
- [CONFIDENCE: high]
- [SUPERSEDES: null]
- [EXPIRES: null]

### Cron failure rate at 19% (8/42 jobs)
- Date: 2026-02-27
- Error signature: 8 cron jobs failing — 3 X/Twitter (known dead), 5 others (Innovation Scout, iOS sync, QMD Chrome, Daily Maintenance, +1)
- Trigger path: Gateway health log review
- Root cause: X/Twitter free tier can't post; other jobs have stale configs or missing deps
- Fix: Disable X/Twitter cron jobs (free tier, no API access). Investigate remaining 5.
- Prevention check: Cron health dashboard; auto-disable after 3 consecutive failures per AGENTS.md policy
- [CONFIDENCE: high]
- [SUPERSEDES: null]
- [EXPIRES: null]

### env-harvesting skill pattern still active
- Date: 2026-02-27
- Error signature: mission-control and x-twitter skills flagged 2026-02-25, still not quarantined
- Trigger path: Follow-up from 2026-02-25 review
- Root cause: No action taken on prior finding
- Fix: Quarantine or review these skills before next review cycle
- Prevention check: Track remediation of prior findings; add SLA (48h for high-confidence items)
- [CONFIDENCE: high]
- [SUPERSEDES: null]
- [EXPIRES: null]

## 2026-02-25 Security Review Entries
- Date: 2026-02-25
- Error signature: `env-harvesting` code-safety hits in custom skills (`mission-control`, `x-twitter`)
- Trigger path: `openclaw security audit --deep`
- Root cause: Skill scripts access environment variables and perform outbound network requests in the same flow.
- Fix: Quarantine these skills until reviewed; remove or refactor network paths to explicit allowlisted endpoints and no broad env reads.
- Prevention check: Add pre-merge static rule to block env-read+network-send combos and require signed review for third-party skills.
- [CONFIDENCE: high]
- [SUPERSEDES: null]
- [EXPIRES: null]

- Date: 2026-02-25
- Error signature: Repeated OAuth callback loopback redirect (`Location: https://0.0.0.0:3000/dashboard`)
- Trigger path: BuildBid auth smoke + header probe artifacts
- Root cause: Production callback host canonicalization still unresolved.
- Fix: Deploy callback canonicalization patch and gate release on external callback header probe.
- Prevention check: Add CI/prod canary that fails on loopback/localhost redirects.
- [CONFIDENCE: high]
- [SUPERSEDES: null]
- [EXPIRES: null]

- Date: 2026-02-25
- Error signature: Missing runtime secrets in cron (`TEST_SESSION_COOKIE`, `BACKUP_PASSPHRASE`)
- Trigger path: Auth live-matrix skips and backup integrity drill startup failure
- Root cause: Incomplete secret injection in cron execution environment.
- Fix: Standardize required-env manifest and preflight secret check before each scheduled job.
- Prevention check: Hard-fail cron jobs at preflight with actionable missing-key output; maintain secret inventory doc.
- [CONFIDENCE: high]
- [SUPERSEDES: null]
- [EXPIRES: null]

- Date: 2026-02-25
- Error signature: `Connect call failed ('127.0.0.1', 4222)` during state publish
- Trigger path: `sync_backlog_state_events.py --publish`
- Root cause: NATS dependency not guaranteed up/healthy before publisher runs.
- Fix: Add dependency health gate and buffered retry/replay queue for publish path.
- Prevention check: Block publish attempt until NATS health passes; emit one alert on state change only.
- [CONFIDENCE: high]
- [SUPERSEDES: null]
- [EXPIRES: null]
