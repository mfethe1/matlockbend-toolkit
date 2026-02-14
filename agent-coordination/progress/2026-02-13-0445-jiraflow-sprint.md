# JiraFlow — 15-minute coding sprint (2026-02-13 04:45 EST)

## Goal
Fix a production/runtime bug: FastAPI lifespan shutdown referenced `db` without importing it, which could raise `NameError` during graceful shutdowns (deploy rollovers, worker restarts).

## Change shipped
- **Fix:** Import `db` inside the shutdown block before calling `await db.close()`.
- **File:** `src/jiraflow/api/app.py`

## Why this matters
- Prevents noisy shutdown crashes and ensures database pools are closed cleanly.
- Improves deploy/restart reliability (important for revenue: fewer mysterious rollovers).

## Tests
- Could not run pytest in this host environment because `pytest_asyncio` is missing:
  - Error: `ModuleNotFoundError: No module named 'pytest_asyncio'`
  - (Running a minimal test triggers import of `tests/conftest.py` which requires it.)

## Git
- Commit: `6c6cf1e` — "Fix NameError on shutdown: import db in lifespan cleanup"
