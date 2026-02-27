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
