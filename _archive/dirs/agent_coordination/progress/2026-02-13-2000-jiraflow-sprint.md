# JiraFlow 15-minute sprint — 2026-02-13 20:00 (America/Indianapolis)

## Goal
Fix a likely root cause of the "No worker heartbeat detected" health degradation: Redis URL stored as `SecretStr` was being passed into Redis client init without unwrapping, potentially producing an invalid/obfuscated URL and causing API/worker to talk to different Redis instances (or fail to connect).

## Change shipped
- **Fix:** In `CacheManager.init()`, unwrap pydantic `SecretStr` via `.get_secret_value()` before calling `ConnectionPool.from_url()`.
  - File: `src/jiraflow/core/cache.py`
  - Commit: `bc68415` — "Fix Redis SecretStr handling in cache init"

## Notes
- Worker settings already use `settings.redis.url.get_secret_value()`; API/cache init did not.
- This mismatch can manifest as missing worker heartbeat even when the worker is running.

## Verification
- Unit tests could not be run on this host because `pytest_asyncio` is missing.
- Ran: `python3 -m compileall -q src/jiraflow/core/cache.py` (syntax OK).

## Next
- Re-run `/health` in staging/prod after deploy; worker should report healthy once both services use the same Redis URL.
- Add a small unit test for SecretStr unwrapping (requires `pytest_asyncio` in dev deps on this host).
