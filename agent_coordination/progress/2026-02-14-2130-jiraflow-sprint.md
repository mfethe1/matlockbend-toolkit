# JiraFlow — 15m Sprint (2026-02-14 21:30)

## Goal
Make `/health/worker` resilient to Redis client hangs by timeboxing Redis GET/TTL calls.

## Change
- Wrapped Redis `GET` and `TTL` calls inside `check_worker()` with `asyncio.wait_for(..., timeout=2s)`.
- If a Redis call errors/timeouts, we log a warning and continue treating the heartbeat as missing (worker becomes **degraded**, while Redis has its own separate health check).

## Tests
- `source .venv/bin/activate && pytest -q tests/core/test_health_worker.py`
  - Added new regression test: `test_check_worker_redis_get_timeout_is_degraded`

## Commit
- `c30f45b` — "Health: timebox Redis calls in worker heartbeat check"

## Impact
- Prevents a half-open / wedged Redis connection from hanging the health endpoint.
- Keeps monitoring responsive and avoids cascading alerting failures during Redis incidents.
