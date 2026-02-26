# JiraFlow 15-min sprint — 2026-02-14 03:16 ET

## Goal
Reduce false **worker heartbeat degraded** alerts by making the Redis heartbeat TTL/staleness window more forgiving.

## Change
- Added `WorkerSettings.health_check_ttl_factor` (default: `4`) and `health_check_ttl_seconds()` helper.
- Worker heartbeat writes now use `health_check_ttl_seconds()` instead of `interval * 2`.
- API-side worker health check now uses the same TTL-derived window for `max_age_seconds` so "stale" detection matches the worker’s TTL policy.

## Why this matters
When the worker is alive but briefly stalled (CPU spike, GC pause, deploy jitter), the old `interval*2` policy could flap into **degraded**. A more generous TTL reduces noisy alerts and makes real outages easier to spot.

## Tests
- `pytest -q tests/test_worker_healthcheck.py`

## Commit
- `9c556f8` — `worker: make heartbeat TTL more forgiving to reduce false degraded alerts`
