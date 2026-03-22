# JiraFlow 15-min sprint — 2026-02-14 08:47 (ET)

## Goal
Lock in a regression test to prevent the recurring **"worker heartbeat missing"** outage (ARQ worker runs but stops refreshing Redis heartbeat keys).

## Change shipped
- Added `tests/worker/test_worker_heartbeat.py`
  - Asserts `WorkerSettings.cron_jobs` is bound and includes a `health_check` cron job.
  - Async test exercises `WorkerSettings.on_health_check({})` fallback path and verifies JSON heartbeat payload is written to each key in `health_check_keys()`.

## Commands
- `pytest -q tests/worker/test_worker_heartbeat.py`

## Result
- ✅ 2 tests passing

## Commit
- `test(worker): prevent regression of missing heartbeat cron`
