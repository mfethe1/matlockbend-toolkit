# JiraFlow 15-min Sprint — 2026-02-12 10:30 (America/Indianapolis)

## Goal
Remove Redis shutdown deprecation warning + ensure proper pool teardown.

## Change shipped
- Updated FastAPI shutdown hook to call `CacheManager.close()` instead of reaching into `cache._client`.
- Updated `CacheManager.close()` to prefer `aclose()` when available (redis-py 5.x), with fallback to `close()` for compatibility.

## Why it matters
- Prevents noisy deprecation warnings in prod logs.
- Ensures Redis connection pool is disconnected cleanly on shutdown (fewer hanging connections / cleaner deploys).

## Tests
- `uv run pytest -q tests/api/test_health.py`

## Commit
- `6e2d107` — "Fix redis shutdown: use CacheManager.close with aclose support"
