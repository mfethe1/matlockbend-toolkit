# JiraFlow 15-min sprint — 2026-02-14 01:16 EST

## Goal
Harden the `/health/worker` endpoint so monitoring never fails “because healthcheck crashed” when Redis/cache init is unavailable early in boot or misconfigured.

## Change shipped
- `src/jiraflow/core/health.py`
  - In `check_worker()`, wrap `cache.init()` with a defensive `try/except` and return a **DEGRADED** worker result (with `init_error`) instead of raising.
  - Rationale: Redis itself is already covered by `check_redis`; worker heartbeat should report degraded, not explode.

## Tests
Ran focused worker health tests:
- `pytest -q tests/api/test_worker_health_endpoint.py tests/core/test_health_worker.py tests/worker/test_worker_healthcheck_hook.py`
- Result: **8 passed**

## Commit
- `14277d2` — `health: don't crash worker healthcheck when redis init fails`

## Impact
More reliable worker heartbeat monitoring/alerting; avoids false-negative outages caused by the health endpoint throwing during Redis/cache init.
