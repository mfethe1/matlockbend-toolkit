# JiraFlow 15-minute sprint — 2026-02-15 02:45 (America/Indianapolis)

## Goal
Tighten test coverage around cache headers on public health endpoints (prevents proxy/CDN caching of readiness state).

## Change shipped
- Added assertion that `/ready` returns `Cache-Control: no-store, max-age=0`.

## Tests
- `pytest -q tests/api/test_health.py::TestHealthEndpoints::test_readiness_check`

## Commit
- `9d9f232` — `test: assert Cache-Control header on readiness endpoint`
