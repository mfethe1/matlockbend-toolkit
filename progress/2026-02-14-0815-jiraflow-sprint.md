# JiraFlow 15-min sprint (2026-02-14 08:15 ET)

## Goal
Fix the **missing/degraded worker heartbeat** that causes the API `/health` endpoint to report worker as down.

## What I shipped
### Bug fix: Worker heartbeat loop could never start
File: `src/jiraflow/worker/settings.py`

- `on_startup()` called `asyncio.create_task(...)` but **did not import `asyncio`** → `NameError` during worker startup.
- `on_shutdown()` referenced `asyncio.CancelledError` but **did not import `asyncio`** → potential `NameError` during shutdown.

**Change:** added `import asyncio` in both `on_startup()` and `on_shutdown()`.

## Validation
- `python3 -m compileall -q src/jiraflow/worker/settings.py`

## Commit
- `a2b92a9 Fix worker startup: import asyncio for heartbeat loop`

## Notes / Impact
This should restore periodic writes to Redis for `health_check_key`, which unblocks the API’s worker liveness reporting and prevents false “worker degraded” alarms.
