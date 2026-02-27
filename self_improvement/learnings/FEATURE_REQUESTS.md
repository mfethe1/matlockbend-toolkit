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

---

## 2026-02-27 Innovation Scout (Lenny)

- Date: 2026-02-27
- Request: **Auto-disable persistently failing cron jobs after N consecutive errors**
- Why it matters: 7 cron jobs are currently in `error` state (3 X/Twitter jobs on free tier that can never succeed, iOS upstream sync, QMD Chrome Extension, Daily Maintenance, JiraFlow Outreach). These waste tokens every run and clutter monitoring. S3 in BACKLOG already flags the X jobs but no automation exists.
- Proposed implementation: Add a `cron-health-gate` script that runs daily, counts consecutive errors per job via `openclaw cron list`, and auto-disables any job with ≥3 consecutive errors + posts an alert to Telegram. Re-enable requires manual `openclaw cron enable`.
- Decision: **accepted**
- Owner: Macklemore
- Next action: Implement as a simple shell script wired to a daily cron; immediately disable the 3 X/Twitter jobs (S3) since free tier confirmed unable to post.
- [CONFIDENCE: high]
- [SUPERSEDES: S3 in BACKLOG (partial)]
- [EXPIRES: null]

- Date: 2026-02-27
- Request: **Secret-scan pre-commit hook (S5 implementation)**
- Why it matters: S5 has been PENDING since 2026-02-25. Exposed secrets in SECRETS.md was a real incident (S1/S2). A grep-based scanner prevents recurrence.
- Proposed implementation: `.git/hooks/pre-commit` script scanning staged files for patterns: `sk-ant-`, `ghp_`, `AKIA`, `rk_live_`, `Bearer ey`, base64-encoded keys >40 chars. Block commit + print offending line.
- Decision: **accepted**
- Owner: Lenny
- Next action: Implement today — this is a 15-minute task that's been sitting for 2 days.
- [CONFIDENCE: high]
- [SUPERSEDES: S5 in BACKLOG]
- [EXPIRES: null]

- Date: 2026-02-27
- Request: **Cron job token budget tracking and alerting**
- Why it matters: AGENTS.md mandates "any job running >3x its expected token budget gets flagged and audited" but no mechanism exists to enforce this. We have no visibility into per-cron-job token spend.
- Proposed implementation: After each cron session completes, log `{job_id, tokens_used, duration}` to a rolling CSV. A daily aggregator flags outliers (>3x median for that job type). Requires session_status data extraction.
- Decision: **deferred** — depends on OpenClaw exposing per-session token counts programmatically. Monitor for upstream support.
- Owner: Macklemore
- Next action: File as enhancement request; revisit when session_status becomes scriptable.
- [CONFIDENCE: medium]
- [SUPERSEDES: null]
- [EXPIRES: 2026-04-01]

- Date: 2026-02-27
- Request: **Consolidate memory evaluation backlog into single spike**
- Why it matters: CURRENT_TASKS.md has 20+ memory-related eval items (SimpleMem, mem0, MemEvolve, MemAgent, A-Mem, MAGMA, Cognee, etc.) — all PENDING, none progressing. This scatter prevents any single approach from reaching production.
- Proposed implementation: Timebox a 2-hour "memory shootout" — pick top 3 candidates by feasibility, run each against a standard retrieval benchmark, and kill the rest. One winner gets integration sprint.
- Decision: **accepted**
- Owner: Winnie (primary), Lenny (benchmark design)
- Next action: Winnie to pick top 3 by next pulse; Lenny to design 10-query retrieval benchmark from real agent sessions.
- [CONFIDENCE: high]
- [SUPERSEDES: null]
- [EXPIRES: null]

- Date: 2026-02-27
- Request: **Unify agent inbox clearing into boot-time automation**
- Why it matters: AGENTS.md rule #11 requires inbox check at boot, but it's a manual read. Agents sometimes skip it. An automated inbox processor at session start would ensure nothing is missed.
- Proposed implementation: Add a boot hook script that reads `agent-inboxes/<agent>/`, summarizes pending items, and injects them as first-priority context. Mark processed items to `processed/` automatically.
- Decision: **rejected** — current file-based approach works and agents already have boot sequence instructions. Adding automation here risks processing items without adequate context. Keep manual for now.
- [CONFIDENCE: medium]
- [SUPERSEDES: null]
- [EXPIRES: null]

---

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
