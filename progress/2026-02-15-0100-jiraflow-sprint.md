# JiraFlow 15-min sprint — 2026-02-15 01:00 (ET)

## Goal
Fix a startup/shutdown reliability bug in the worker heartbeat/health-check code path.

## Change shipped
- **Bug:** `src/jiraflow/worker/settings.py::on_shutdown()` referenced `asyncio.CancelledError` without importing `asyncio` → would raise **NameError** during shutdown, potentially masking cleanup and leaving stale heartbeat keys.
- **Fix:** Import `asyncio` in `on_shutdown()`.

## Verification
- `python3 -m compileall -q src/jiraflow/worker/settings.py`

## Commit
- `5e3b1ec` — *Fix NameError in worker shutdown (import asyncio)*

## Notes / Impact
- Prevents worker shutdown from erroring during health-check task cancellation.
- Improves reliability of worker cleanup + heartbeat lifecycle (supports accurate `/health` reporting).
