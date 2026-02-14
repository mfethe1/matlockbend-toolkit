# JiraFlow 15-minute sprint — 2026-02-13 04:18 (ET)

## Goal
Add fast, regression-proof coverage for the `X-Request-ID` middleware so log correlation works reliably (critical for debugging customer issues and webhook callbacks).

## Shipped
- ✅ Added `tests/api/test_request_id_middleware.py`
  - Generates UUID when header missing
  - Preserves client-provided `X-Request-ID`
  - Replaces absurdly large IDs (>128 chars) with generated UUID

## Tests
- `uv run python -m pytest -q tests/api/test_request_id_middleware.py`

## Commit
- `aca57e6` — `test: cover X-Request-ID middleware behavior`

## Notes / Follow-ups
- Noticed repeated shutdown log: `database_shutdown_error error="name 'db' is not defined"` during test teardown (likely a small bug in lifespan shutdown path worth fixing later).
