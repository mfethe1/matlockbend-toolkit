# JiraFlow 15-min Sprint — 2026-02-13 10:00 (ET)

## Goal
Expose build metadata (git SHA + build time) via the API so production support can quickly identify what’s deployed.

## Changes Shipped
- Added optional `build_sha` + `build_time` settings (env-driven) to `Settings`.
- Extended `/version` endpoint to always include `build_sha` and `build_time` keys (nullable in dev).
- Updated health API tests to assert the new keys are present.

## Files Changed
- `src/jiraflow/core/config.py`
- `src/jiraflow/api/routes/health.py`
- `tests/api/test_health.py`

## Tests
- `uv run pytest tests/api/test_health.py`

## Commit
- `2136247` — Expose build sha/time on /version endpoint

## Notes / Follow-ups
- Set `BUILD_SHA` and `BUILD_TIME` (or whatever env var mapping we choose) in Railway env at deploy time.
  - Current settings names are `build_sha` / `build_time` (Pydantic will map env vars per existing convention).
