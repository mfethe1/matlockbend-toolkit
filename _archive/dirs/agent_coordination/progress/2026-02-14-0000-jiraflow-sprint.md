# JiraFlow — 15-min sprint (2026-02-14 00:00 EST)

## Goal
Make the `/health/worker` probe more reliable by ensuring a heartbeat key without a parseable timestamp is **not** reported as healthy.

## Change shipped
- Updated `check_worker()` to mark worker status as **DEGRADED** when:
  - the Redis heartbeat payload is not valid JSON, or
  - it’s missing `ts`, or
  - `ts` is present but not parseable.
- Added unit test coverage for the missing-`ts` case.

## Why
Previously, any existing Redis key (even malformed / missing timestamp) could be treated as **healthy**, which can mask worker-stall incidents and produce false-green monitoring.

## Tests
- `uv run -m pytest -q tests/core/test_health_worker.py`

## Commit
- `6afbed4` — `health: degrade when worker heartbeat timestamp missing`
