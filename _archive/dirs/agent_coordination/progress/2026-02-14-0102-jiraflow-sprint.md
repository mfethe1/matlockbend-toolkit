# JiraFlow 15-min sprint (2026-02-14 01:02 EST)

## Goal
Fix likely root cause for missing `/health/worker` heartbeat in production: ARQ provides a raw Redis connection at `ctx["redis"]`, but our heartbeat hook only wrote via `ctx["cache"]` / global cache.

## Change shipped
- Updated `WorkerSettings.on_health_check` to:
  - Prefer `ctx["redis"]` when present and write heartbeats directly to it
  - Fall back to `ctx["cache"]` / global `jiraflow.core.cache.cache` only when needed
- Updated/added tests:
  - Adjusted existing test to account for env-scoped + legacy heartbeat keys
  - Added test proving we do *not* touch global cache when `ctx["redis"]` is provided

## Files
- `src/jiraflow/worker/settings.py`
- `tests/worker/test_worker_healthcheck_hook.py`

## Tests
- `uv run pytest -q tests/worker/test_worker_healthcheck_hook.py`

## Commit
- `8fb1957` — `worker: write heartbeat using ctx redis when available`
