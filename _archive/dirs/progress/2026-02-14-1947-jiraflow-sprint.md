# JiraFlow — 15-minute sprint (2026-02-14 19:47 ET)

## Goal
Prevent proxy/CDN caching of health probe responses (can cause stale “healthy” or “unhealthy” states in monitoring).

## Change shipped
- Added `Cache-Control: no-store, max-age=0` to these endpoints:
  - `GET /health`
  - `GET /ready`
  - `GET /health/worker`
  - `GET /status`
- Updated tests to assert the header is present on:
  - `GET /health`
  - `GET /api/v1/health/worker`

## Files changed
- `src/jiraflow/api/routes/health.py`
- `tests/api/test_health.py`

## Verification
- Ran `python3 -m compileall` on touched files (env lacks pytest deps, so full test suite could not be executed here).

## Commit
- `d73e55b` — Add no-store cache headers to health endpoints
