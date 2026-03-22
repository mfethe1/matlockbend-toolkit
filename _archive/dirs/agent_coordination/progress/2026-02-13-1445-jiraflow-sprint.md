# JiraFlow 15-min sprint (2026-02-13 14:45 EST)

## Goal
Add quick regression coverage for the **X-Request-ID** middleware so we never lose request correlation in prod.

## Shipped
- Added `tests/api/test_request_id.py` covering:
  - Generates `X-Request-ID` when missing
  - Preserves provided `X-Request-ID`
  - Regenerates when incoming header is absurdly long (>128)

## Tests
- `uv run pytest -q tests/api/test_request_id.py` (3 passed)

## Commit
- `d3c1d0f` — `test(api): cover X-Request-ID middleware behavior`
