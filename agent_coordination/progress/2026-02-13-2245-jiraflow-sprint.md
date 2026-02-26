# JiraFlow 15-min Sprint — 2026-02-13 22:45 (ET)

## Goal
Quick win to improve production debugging for the known issue: API up but background worker appears stalled/missing heartbeat.

## Shipped
Enhanced the *remote* `jiraflow health` command in the legacy Click CLI (`src/jiraflow/cli/tool.py`) to surface:
- API liveness (`/api/v1/health`)
- Dependency readiness summary (`/api/v1/ready`)
- Worker heartbeat probe (`/api/v1/health/worker`) including `age_seconds` when present

Also returns a non-zero exit code when any component is `unhealthy`/`not_ready` so it can be used in scripts/cron monitoring.

## Tests
- `uv run pytest -q tests/core/test_health_worker.py`

## Commit
- `0e2cdef` — `cli: improve remote health to include readiness + worker`

## Next (optional)
- Wire this command into a lightweight cron/monitor script that pings production/staging and posts alerts when worker heartbeat is missing.
