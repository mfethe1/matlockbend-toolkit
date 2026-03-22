# JiraFlow 15-min Sprint — 2026-02-13 20:45 (ET)

## Goal
Expose a **public/unauth** endpoint to monitor the background worker heartbeat (Redis key `jiraflow:worker:health`) so ops can alert when the worker stalls without needing authenticated `/status`.

## Shipped
- Added `GET /health/worker` (also available under `/api/v1/health/worker` via existing router mounting)
  - Returns **200** when heartbeat present
  - Returns **503** when missing/unhealthy
  - Includes decoded heartbeat details (host/pid/queue/ts when available)
- Added tests covering both healthy + missing heartbeat cases.

## Code
- `src/jiraflow/api/routes/health.py`
- `tests/api/test_worker_health_endpoint.py`

## Test
- `uv run pytest -q -k worker_health_endpoint`

## Commit
- `025ea9c` — Add unauthenticated worker heartbeat health endpoint

## Why this matters
Worker stalls were previously only visible via detailed (auth-gated) health; this provides a simple monitoring target for Railway/UptimeRobot/etc.
