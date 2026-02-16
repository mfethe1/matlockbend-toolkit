# JiraFlow 15-min Sprint — 2026-02-12 19:30 (ET)

## Goal
Small monitoring/ops quick win: make `/status` response include `environment` (parity w/ `/health` + `/version`), and lock the schema with a unit test.

## Changes shipped
- Added `environment` to `DetailedHealthResponse` and `/status` response payload.
- Added async API test to enforce `/status` schema + basic check payload shape.

## Files
- `src/jiraflow/api/routes/health.py`
- `tests/api/test_health.py`

## Tests
- Attempted: `pytest -q tests/api/test_health.py::test_status_endpoint_includes_environment_and_checks`
- Result: blocked by missing dev dependency `pytest-asyncio` (conftest raises).
  - Suggested fix: `uv sync --group dev`

## Commit
- `adc478a` — `health: include environment in /status response`
