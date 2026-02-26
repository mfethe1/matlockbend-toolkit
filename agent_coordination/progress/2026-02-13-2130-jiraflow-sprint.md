# JiraFlow 15-min Sprint (2026-02-13 21:30 ET)

## Goal
Improve observability for the JiraFlow background worker heartbeat check so production alerts have better diagnostics.

## Change shipped
- Enhanced `check_worker()` health check to include Redis TTL (`redis_ttl_seconds`) for the worker heartbeat key in the returned `details` payload.
  - Helps distinguish “key missing” vs “key exists but about to expire” and aids debugging Redis expiry/config issues.

## Files changed
- `src/jiraflow/core/health.py`
- `tests/core/test_health_worker.py`

## Tests
- Attempted: `pytest -q tests/core/test_health_worker.py`
- Blocker: `pytest_asyncio` missing in this host’s global pytest environment (module import failure from `tests/conftest.py`).

## Commit
- `9ddb5e6` — "Add Redis TTL to worker health diagnostics"

## Next
- Ensure the production worker process is actually running / connected to the same Redis instance as the API.
- Consider adding TTL + keyspace (Redis URL) to `/health/worker` output and/or alert payload.
