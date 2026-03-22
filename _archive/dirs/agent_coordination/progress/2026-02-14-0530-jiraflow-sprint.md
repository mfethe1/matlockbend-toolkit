# JiraFlow — 15-minute sprint (2026-02-14 05:30 ET)

## Goal
Add a lightweight, cron-friendly check that detects when the background worker heartbeat is missing/stale even if the API is up.

## What I shipped
- **New script:** `jira_agent_local/scripts/check_worker_health.py`
  - Calls `GET /health/worker`
  - Exit codes: `0` healthy, `2` degraded/unhealthy, `3` request/parse error
  - Config via `--base-url` or `JIRAFLOW_BASE_URL`

## Why this matters
We already expose `/health/worker`, but we didn’t have a simple **external monitor hook** that can be run from cron/UptimeRobot/Railway job to alert on worker stalls (a known production issue).

## Tests
- `python3 -m py_compile scripts/check_worker_health.py` ✅
- `pytest ...` ❌ (host pytest environment missing `pytest_asyncio`)

## Commit
- `129ec69` — "Add script to monitor worker heartbeat endpoint"

## Next (if we do another sprint)
- Add a tiny Railway cron/job (or OpenClaw cron) that runs this script against production and posts to Telegram on non-zero exit.
- Fix local test environment (install project deps / use `uv run pytest`) so worker-health tests can run in CI.
