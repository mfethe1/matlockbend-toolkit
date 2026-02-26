# JiraFlow 15-min Sprint — 2026-02-14 18:45 (America/Indianapolis)

## Goal
Add missing test coverage for the worker heartbeat cron scheduling logic so we don’t silently regress sub-minute scheduling (critical for keeping `/health/worker` green).

## Change
- Added tests validating `_build_cron_jobs()` behavior:
  - Sub-minute intervals that divide 60s (e.g. 15s) schedule multiple seconds per minute: `{0,15,30,45}`
  - Non-divisors / >60s fall back to once per minute: `{0}`

## Tests
- `uv run pytest -q tests/worker/test_worker_settings.py`

## Commit
- `4bfd3b8` — `test(worker): cover cron scheduling for health check intervals`
