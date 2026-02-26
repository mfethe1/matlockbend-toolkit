# 2026-02-13 23:00 — JiraFlow — 15-minute sprint

## Goal
Ship a concrete reliability/observability quick win related to the reported production issue: **worker heartbeat missing/degraded**.

## Change shipped
- Added regression tests ensuring **ARQ worker periodic hook** is exposed under the exact name `health_check` (ARQ requirement), and that the hook implementation remains async.
- Also asserts the configured Redis heartbeat key is non-empty.

File:
- `tests/test_worker_healthcheck_hook.py`

## Why this matters
If the `health_check` hook name regresses (or gets renamed), the worker stops emitting Redis heartbeats, causing `/api/v1/health/worker` to report degraded and masking real worker issues.

## Tests
- `uv run pytest -q tests/test_worker_healthcheck_hook.py`

## Commit
- `de74f67` — `test(worker): ensure ARQ health_check hook is exposed`

## Next (if continuing)
- Add an integration-ish test using a fake redis (or docker redis) to verify `on_health_check` actually writes `WorkerSettings.health_check_key` with TTL.
- Confirm production worker is running ARQ periodic health hook (logs/Redis key).
