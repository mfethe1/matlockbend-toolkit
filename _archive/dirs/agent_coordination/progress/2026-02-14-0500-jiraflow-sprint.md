# JiraFlow 15-min sprint — 2026-02-14 05:00 (America/Indianapolis)

## Goal
Add fast, reliable test coverage around the Redis worker heartbeat logic to prevent regressions (addresses prior "worker heartbeat missing" alerts).

## Shipped
- Added `tests/worker/test_worker_settings.py`
  - Verifies `WorkerSettings.health_check_ttl_seconds()` never drops below 30s and scales with interval×factor
  - Verifies `WorkerSettings.health_check_keys()` uses env-scoped key prefix (`jiraflow:<env>:worker:health`) and keeps legacy key

## Tests
- `pytest -q tests/worker/test_worker_settings.py`

## Commit
- `b395a7b` — `test(worker): cover health check TTL + env-scoped heartbeat keys`
