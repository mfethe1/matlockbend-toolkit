# JiraFlow 15-min Sprint (2026-02-13 19:31 ET)

## Goal
Small, concrete reliability win: ensure the service discovery/registry heartbeat timestamps are consistently timezone-aware UTC, and lock behavior in tests.

## Changes
- `src/jiraflow/maintenance/discovery.py`
  - Fixed import ordering (no imports after code).
  - Switched `register()` instance id timestamp + `heartbeat()` timestamp to use the shared `utcnow()` helper.
- Added unit tests:
  - `tests/maintenance/test_service_registry_heartbeat.py`
    - Verifies `heartbeat()` updates `last_heartbeat` with tz-aware UTC and promotes `STARTING -> HEALTHY`.
    - Verifies unknown instance returns `False`.

## Tests
- `uv run pytest -q tests/maintenance/test_service_registry_heartbeat.py`

## Commit
- `eb41794` — `test: ensure service registry heartbeat uses tz-aware utcnow`
