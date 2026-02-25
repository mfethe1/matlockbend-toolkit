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
