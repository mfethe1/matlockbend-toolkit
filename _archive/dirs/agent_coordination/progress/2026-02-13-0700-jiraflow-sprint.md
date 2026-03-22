# JiraFlow — 15-min Sprint — 2026-02-13 07:00 (America/Indianapolis)

## Goal
Prevent stale / cached health responses from proxies/edge caches by adding explicit no-cache headers to all health/status endpoints.

## Changes Shipped
- Added helper `_set_no_cache_headers()` in `src/jiraflow/api/routes/health.py`.
- Applied `Cache-Control: no-store` + `Pragma: no-cache` to:
  - `/health`, `/ready`, `/status`, `/version`, `/startup`, `/circuits`, `/circuits/{name}/reset`, `/degradation`, `/metrics`
- Updated tests to assert `cache-control == no-store` for core endpoints.

## Tests
- `uv run pytest -q tests/api/test_health.py`

## Commit
- `936ee1e` — `health: add no-store headers to health endpoints`
