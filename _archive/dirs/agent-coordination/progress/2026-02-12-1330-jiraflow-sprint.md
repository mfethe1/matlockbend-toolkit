# JiraFlow 15-min Sprint — 2026-02-12 13:30 (ET)

## Goal
Add a lightweight performance signal to every API response for easier debugging/monitoring.

## Change shipped
- Added `X-Response-Time-ms` header to all responses (set in request logging middleware).
- Added a regression test to assert header presence + parseability.

## Tests
- `uv run pytest -q` (full suite) ✅ (1324 passed, 447 skipped)
- `uv run pytest -q tests/api/test_response_time_header.py` ✅

## Commit
- `api: add X-Response-Time-ms header` (9ad6507)

## Notes
- Header value is a stringified float (rounded to 2 decimals), milliseconds.
