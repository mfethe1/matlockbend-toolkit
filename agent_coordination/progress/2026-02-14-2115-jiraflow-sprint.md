# 2026-02-14 21:15 — JiraFlow — 15m sprint

## Goal
Harden worker heartbeat health check parsing so monitoring doesn’t falsely report a degraded worker when a producer emits an ISO timestamp without timezone info.

## Change shipped
- **Fix:** `check_worker()` now treats **naive ISO timestamps (no tzinfo)** as **UTC** instead of throwing a tz-aware subtraction error and downgrading worker health.
  - Applies to both Redis heartbeat payloads (`details["ts"]`) and the local heartbeat fallback file.
- **Tests:** Added regression test `test_check_worker_naive_timestamp_assumes_utc`.

## Why it matters
Prevents false “worker degraded” signals due to timestamp formatting differences across producers or manual debug writes—reducing alert noise and avoiding accidental automation outages.

## Commands
- Tests:
  - `pytest -q tests/core/test_health_worker.py::test_check_worker_naive_timestamp_assumes_utc`

## Commit
- `211dbdc` — Fix worker heartbeat parsing for naive timestamps
