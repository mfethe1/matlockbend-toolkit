# JiraFlow — 15m Sprint (2026-02-14 00:15 EST)

## Goal
Reduce false alarms / ambiguity around the **missing worker heartbeat** in production by preventing Redis key collisions between environments.

## Change shipped
**Env-scoped worker heartbeat keys (with legacy fallback)**

- Worker now writes its heartbeat payload to:
  - `jiraflow:<environment>:worker:health` (primary)
  - `jiraflow:worker:health` (legacy)
- API health check now:
  - tries the env-scoped key first, then the legacy key
  - returns `details.redis_keys_tried` and `details.redis_key` (when found)

This makes it much easier to diagnose cases where staging/prod are accidentally pointing at the same Redis, or multiple workers are stepping on the same key.

## Files changed
- `src/jiraflow/worker/settings.py`
- `src/jiraflow/core/health.py`

## Tests
- `uv run pytest -q tests/core/test_health_worker.py`

## Commit
- `c9c5637` — Fix worker heartbeat key collisions by env-scoping Redis key
