# JiraFlow 15-min sprint — 2026-02-13 13:00 (America/Indianapolis)

## Goal
Prevent the API from starting up "successfully" when the database failed to initialize during FastAPI lifespan startup.

## Change shipped
- Updated `src/jiraflow/api/app.py` lifespan startup to:
  - run DB/Redis/workers init concurrently
  - **fail fast** if DB init raised an exception
  - log non-critical init failures for Redis/workers

## Why it matters
DB init is a hard dependency for serving most requests. Previously, `asyncio.gather(..., return_exceptions=True)` could swallow DB init failures and continue startup, leaving a broken-but-running service.

## Verification
- `python3 -m compileall -q src/jiraflow/api/app.py`

## Commit
- `0993cc4` — Fail startup if DB init fails during FastAPI lifespan
