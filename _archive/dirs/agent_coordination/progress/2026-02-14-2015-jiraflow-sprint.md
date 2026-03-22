# JiraFlow — 15-minute sprint (2026-02-14 20:15 ET)

## Goal
Reduce risk of future “worker heartbeat missing” incidents by hardening + testing the ARQ health_check scheduling logic.

## Changes shipped
- **Safer default heartbeat TTL factor**
  - `WorkerSettings.health_check_ttl_seconds()` now defaults to **10x interval** when `health_check_ttl_factor` is absent (previously 4x).
  - This matches the intent in comments and avoids false negatives if a future refactor drops the attribute.
- **New tests for cron second-offset scheduling**
  - Verifies `_build_cron_jobs()` schedules multiple seconds per minute when `health_check_interval` divides 60 (e.g., 15s → `[0, 15, 30, 45]`).
  - Verifies fallback to once/minute for odd intervals (e.g., 61s).
  - Adds regression tests for TTL defaults/min TTL.

## Tests
- `uv run pytest -q tests/worker/test_worker_healthcheck_cron_interval.py`

## Git
- Commit: `d2b319d` — `worker: test cron interval scheduling + safer default heartbeat TTL`

## Impact
- Prevents accidental regression where workers stop emitting heartbeats at intended cadence.
- Makes heartbeat liveness more resilient to config drift/refactors.
