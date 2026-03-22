# JiraFlow Sprint (15 min) — 2026-02-12 09:02 ET

## Goal
Propagate inbound `X-Request-ID` when provided (and safe) so customer support/log correlation works across proxies/load balancers.

## Changes shipped
- Updated FastAPI request-id middleware to:
  - Accept inbound `X-Request-ID` when it matches a safe, bounded pattern (`[A-Za-z0-9._-]{1,64}`)
  - Otherwise generate a new UUIDv4
  - Always echo the final value back on the response header `X-Request-ID`
- Added tests to verify:
  - Request ID generated when missing
  - Safe ID propagated
  - Unsafe header replaced

## Tests
- `uv run pytest -q tests/api/test_request_id.py`

## Commit
- `e16ccfc` — Propagate safe X-Request-ID header

## Notes / follow-ups
- Consider also surfacing `request_id` into JSON API responses (meta) consistently, not just the header.
