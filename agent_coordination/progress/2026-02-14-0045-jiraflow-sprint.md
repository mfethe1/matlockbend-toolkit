# JiraFlow 15-min sprint — 2026-02-14 00:45

## Goal
Fix potential cause of "worker heartbeat missing" by ensuring ARQ hooks (`health_check`, `on_startup`, etc.) are always callable with the expected signature.

## Change shipped
- Updated `src/jiraflow/worker/settings.py` to use `@staticmethod` for ARQ hooks.
- Avoids subtle descriptor/classmethod binding issues where ARQ boot paths may read callables directly from the class dict, leading to hooks not executing.
- Heartbeat logic remains the same (writes JSON payload with TTL to env-scoped + legacy Redis keys).

## Testing
- Ran `python3 -m compileall` for the modified module.
- `pytest` could not be run on this host due to missing `pytest_asyncio` in the global environment.

## Commit
- `Fix ARQ worker heartbeat hooks using staticmethods` (a8a5463)

## Follow-up
- When deployed, validate via:
  - `GET /api/v1/health/worker`
  - Redis keys: `jiraflow:<env>:worker:health` and `jiraflow:worker:health`
