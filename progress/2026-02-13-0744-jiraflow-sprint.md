# JiraFlow 15-min Sprint — 2026-02-13 07:44 ET

## Goal
Add build/commit metadata to health/version endpoints so production debugging can pinpoint the exact deployed revision.

## Shipped
- Added `settings.build_sha` (env aliases: `BUILD_SHA`, `COMMIT_SHA`, `GIT_SHA`, `RAILWAY_GIT_COMMIT_SHA`, `VERCEL_GIT_COMMIT_SHA`).
- Included `build_sha` in:
  - `GET /health` (and `/api/v1/health`)
  - `GET /status` (admin)
  - `GET /version` (and `/api/v1/version`)
- Updated API tests to assert `build_sha` field exists.

## Notes
- Attempted to run `pytest tests/api/test_health.py`, but the suite appears to hang during dependency checks/fixtures on this host. (I switched to creating a local venv in `/tmp` via `uv sync --extra dev` to avoid SMBFS slowness; tests still hung.)

## Commit
- `Expose build SHA in health/version endpoints` (1ac6a24)
