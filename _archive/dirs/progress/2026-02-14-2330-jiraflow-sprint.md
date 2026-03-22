# 2026-02-14 23:30 — JiraFlow — 15-min sprint

## Goal
Prevent worker health false-negatives by eliminating drift between the ARQ worker heartbeat key and the API health check.

## Change shipped
- Updated `check_worker()` (API health system) to read the heartbeat key from `WorkerSettings.health_check_key` instead of hardcoding `"jiraflow:worker:health"`.
- Made freshness threshold derive from `WorkerSettings.health_check_interval` (with a conservative floor) so the API and worker stay aligned if cadence changes.
- Added a regression test asserting the API uses the same key as the worker.

## Tests
- `uv run pytest -q tests/core/test_health_worker_key.py tests/core/test_health_subset_cache.py`

## Commit
- `45b6b86` — `health: use WorkerSettings heartbeat key for worker check`

## Impact
This reduces the chance that production gets marked `DEGRADED` due to a simple constant mismatch (worker heartbeating under one key while the API probes another).
