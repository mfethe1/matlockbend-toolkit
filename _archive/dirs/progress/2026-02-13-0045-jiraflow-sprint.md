# JiraFlow 15-min Sprint — 2026-02-13 00:45 (ET)

## Goal
Prevent CDN/proxy/browser caching of health/probe endpoints so ops dashboards and Kubernetes probes always reflect real-time state.

## Shipped
- Added `Cache-Control: no-store` on health/ops endpoints:
  - `/health`, `/ready`, `/status`, `/version`, `/startup`, `/circuits`, `/degradation`, `/metrics`
- Updated tests to assert the header is present.

## Code
- `src/jiraflow/api/routes/health.py`
- `tests/api/test_health_routes.py`

## Tests
Unable to run locally on this host due to missing dev dependency `pytest-asyncio` (tests exit early from `tests/conftest.py`).

Suggested fix when convenient:
- `make sync` or `uv sync --group dev`
- Then: `make test` or `pytest -q tests/api/test_health_routes.py`

## Git
- Commit: `fcccdfd` — `ops: prevent caching of health endpoints`
