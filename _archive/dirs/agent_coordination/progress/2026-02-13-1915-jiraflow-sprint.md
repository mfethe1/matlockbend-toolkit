# JiraFlow 15-min sprint — 2026-02-13 19:15 ET

## Goal
Fix a subtle but high-impact bug: **naive UTC datetimes** (via `datetime.utcnow`) were being mixed with **timezone-aware** UTC datetimes (`datetime.now(UTC)`), which can raise `TypeError` during subtraction and silently break heartbeat/cleanup loops.

This directly relates to the observed **"worker heartbeat missing/degraded"** symptom: any registry/presence timeout logic doing `now(UTC) - last_heartbeat` can crash if `last_heartbeat` is naive.

## Changes shipped
- Added a shared `utcnow()` helper returning timezone-aware UTC (`datetime.now(UTC)`).
- Updated the following models to use timezone-aware defaults:
  - `src/jiraflow/maintenance/discovery.py`: `ServiceInstance.registered_at`, `ServiceInstance.last_heartbeat`
  - `src/jiraflow/excellence/collaboration.py`: `UserPresence.last_active`, `UserPresence.last_heartbeat`, and other timestamp fields used in arithmetic
- Added a lightweight regression test file:
  - `tests/core/test_timezone_aware_datetimes.py`

## Tests
- `pytest` could not be executed on this host due to missing `pytest_asyncio` in the current Python environment.
- Test file is included for CI/dev environments where dependencies are installed.

## Commit
- `3fbc12f` — `Fix timezone-aware UTC defaults for heartbeats`

## Notes / follow-ups
- If we want local test runs to work on this host, install dev deps (including `pytest-asyncio`, `structlog`, etc.) or run tests inside the project’s configured virtualenv/container.
- Consider running a quick production/staging check: ensure worker/service registry cleanup loop is running and no longer throwing naive/aware datetime exceptions.
