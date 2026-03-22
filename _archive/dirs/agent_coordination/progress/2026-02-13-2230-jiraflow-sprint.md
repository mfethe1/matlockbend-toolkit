# JiraFlow 15-minute sprint (2026-02-13 22:30 America/Indianapolis)

## Goal
Fix a likely cause of the **"worker heartbeat missing"** degraded health status in production.

## Change
ARQ worker heartbeat hook `WorkerSettings.on_health_check()` previously **returned early** if `ctx` did not include an initialized `cache`.

In some ARQ entrypoints/environments, the periodic hook context may not inject `cache`, causing the worker to **never write** the Redis heartbeat key (`jiraflow:worker:health`).

### Implemented
- Updated `WorkerSettings.on_health_check()` to fallback to the global `jiraflow.core.cache.cache` (initializing it if needed) when `ctx["cache"]` is missing.
- Added a unit test to ensure the heartbeat is still written when ctx lacks cache.

## Tests
- `uv run pytest tests/core/test_health_worker.py tests/worker/test_worker_healthcheck_hook.py`

## Git
- Commit: `fdce1b7` — "Fix worker heartbeat when ARQ ctx missing cache"

## Expected impact
- Worker should reliably update `jiraflow:worker:health` in Redis.
- `/health/worker` should flip from degraded (no heartbeat) to healthy when the worker is running.

## Follow-ups
- Deploy to staging/prod and verify `/health` and `/health/worker`.
- If still degraded, next suspect is Redis connectivity/credentials in worker service env vars.
