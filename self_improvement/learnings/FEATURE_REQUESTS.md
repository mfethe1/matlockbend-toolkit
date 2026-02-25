# FEATURE_REQUESTS.md

Ideas for improving agent quality, reliability, and speed.

## Entry template
- Date:
- Request:
- Why it matters:
- Proposed implementation:
- Decision: accepted|rejected|deferred
- Owner:
- Next action:
- [CONFIDENCE: high|medium|low]
- [SUPERSEDES: <entry-id-or-null>]
- [EXPIRES: <date-or-null>]

## 2026-02-25 — Daily Innovation Scout Council (cron:42fdf2df)

- Date: 2026-02-25
- Request: Add a shared cron preflight manifest checker that verifies required env keys per job before execution.
- Why it matters: Multiple active blockers are still "missing creds/secrets" at runtime (e.g., OAuth live matrix + backup drill), causing avoidable red runs and noisy backlog churn.
- Proposed implementation: Create `scripts/cron_preflight.py` with job profiles (required env vars, optional vars, severity), add `--json` output + non-zero exit on missing required keys, and call it at the top of cron wrappers (`lenny_cron_guard.sh`, backup drill, BuildBid smoke jobs).
- Decision: accepted
- Owner: Macklemore
- Next action: ship script + wire into 3 highest-failure cron jobs first.
- [CONFIDENCE: high]
- [SUPERSEDES: null]
- [EXPIRES: null]

- Date: 2026-02-25
- Request: Automate callback loopback regression gate for BuildBid auth.
- Why it matters: `/auth/callback` loopback redirects (`0.0.0.0`) are still recurring and only discovered after manual probe review.
- Proposed implementation: Add a standalone gate (`buildbid/scripts/check_callback_redirect.ts`) that fails CI/cron if Location host is localhost/127.0.0.1/0.0.0.0 in prod; publish artifact + automatic backlog state update.
- Decision: accepted
- Owner: Macklemore
- Next action: implement script and wire into `npm run qa:oauth-auth-smoke` + 4-hour pressure pack.
- [CONFIDENCE: high]
- [SUPERSEDES: null]
- [EXPIRES: null]

- Date: 2026-02-25
- Request: Auto-dedupe repeated backlog status snapshots (fanout blocks) into compact daily rollups.
- Why it matters: BACKLOG readability is degrading due to repeated near-identical 2-hour fanout blocks, slowing triage.
- Proposed implementation: Build `scripts/backlog_rollup.py` to collapse repeated sections by task/lane and keep only latest state + evidence deltas.
- Decision: accepted
- Owner: Winnie
- Next action: prototype on BuildBid fanout sections and produce side-by-side diff for approval.
- [CONFIDENCE: medium]
- [SUPERSEDES: null]
- [EXPIRES: null]

- Date: 2026-02-25
- Request: Auto-run full live OAuth matrix every cron cycle regardless of credential presence by injecting synthetic fallback credentials.
- Why it matters: Would reduce SKIP counts, but introduces false confidence and test contamination risk.
- Proposed implementation: Force fallback secrets in runner if missing.
- Decision: rejected
- Owner: Team
- Next action: keep explicit SKIP + preflight fail-fast; only run live matrix with real scoped test credentials.
- [CONFIDENCE: high]
- [SUPERSEDES: null]
- [EXPIRES: null]
