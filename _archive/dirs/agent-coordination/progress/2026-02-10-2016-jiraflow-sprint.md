# JiraFlow – 15-minute sprint (2026-02-10 20:16 EST)

## Goal
Prevent malformed external timestamps (webhook payloads) from crashing the webhook handler.

## Change shipped
- Hardened `parse_iso_datetime()` in `src/jiraflow/api/routes/webhooks.py` to return `None` on `ValueError` instead of raising.
- Added pytest coverage for:
  - None/empty input
  - Valid `...Z` timestamps
  - Invalid timestamps

## Tests
- `uv run pytest -q tests/api/test_webhooks_utils.py`

## Commit
- `1065729` – "Harden webhook datetime parsing"

## Notes
This is defensive hardening: webhook timestamps are untrusted input and should never take down the entire webhook endpoint.
