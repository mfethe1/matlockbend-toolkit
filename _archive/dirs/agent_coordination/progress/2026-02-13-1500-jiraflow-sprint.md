# JiraFlow 15-Minute Sprint — 2026-02-13 15:00 (America/Indianapolis)

## Goal
Remove noisy Redis shutdown deprecation warning (redis-py asyncio client deprecates `.close()` in favor of `.aclose()`).

## Change
- Updated FastAPI shutdown logic to prefer `await redis_client.aclose()` when available; fallback to `await .close()` for older clients.

## Files
- `src/jiraflow/api/app.py`

## Tests
- `pytest -q tests/api/test_health.py`

## Commit
- `497c0c1` — `Fix redis async shutdown using aclose when available`
