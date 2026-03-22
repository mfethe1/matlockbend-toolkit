# JiraFlow — 15-minute sprint (2026-02-14 03:45 ET)

## Goal
Fix a bug in worker heartbeat health detection so stale heartbeats are properly reported as **degraded** (prevents false-healthy on stalled workers).

## Change
- Updated `check_worker()` staleness threshold logic:
  - Redis TTL remains generous (to avoid false *missing heartbeat*)
  - But **staleness** now flags sooner: `max_age = min(ttl_seconds, interval * 3)`
  - Added debug details (`ttl_seconds`, `interval_seconds`) to health output

## Why it matters
We previously could show *healthy* even when the worker heartbeat was old but still within the Redis TTL window. This makes diagnosing “worker stalled” incidents harder.

## Tests
- `uv run pytest -q tests/core/test_health_worker.py::test_check_worker_stale_heartbeat_is_degraded`
- `uv run pytest -q tests/core/test_health_worker.py tests/api/test_worker_health_endpoint.py`

## Commit
- `f4b7ed8 Fix worker heartbeat staleness threshold`
