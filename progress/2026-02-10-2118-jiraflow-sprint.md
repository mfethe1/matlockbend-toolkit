# JiraFlow Sprint — 2026-02-10 21:18 ET

## Goal
Make JiraFlow health checks consistent + safer for platform probes.

## Shipped
- Fixed CLI `jiraflow health` command to call the correct unversioned health endpoints.
  - Previously called `/api/v1/health` (404 in current app wiring).
  - Now calls `/status` and renders per-check status + latency.
- Updated `UsageLimitMiddleware` exempt paths to match actual app routes:
  - Exempt `/health`, `/ready`, `/status` (not `/api/v1/*`).
  - Added doc paths (`/api/docs`, `/api/openapi.json`).
- Improved webhook health endpoint (`/api/v1/webhooks/health`) to include `version` + `timestamp` and clarified it should stay dependency-light.
- Added regression test ensuring `/health` returns `status`, `version`, and ISO timestamp.

## Commands / Tests
- `uv run pytest -q tests/api/test_health.py`

## Commit
- `6b20790 Fix health check paths in CLI and usage limits`

## Notes
This removes an easy footgun (CLI hitting a non-existent path) and ensures health probes won’t get rate/usage limited.
