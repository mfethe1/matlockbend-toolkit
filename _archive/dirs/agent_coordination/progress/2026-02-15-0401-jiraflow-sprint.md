# JiraFlow — 15-minute sprint (2026-02-15 04:01 EST)

## Goal
Quick reliability win in billing pipeline: ensure Stripe webhook idempotency tracking uses timezone-aware UTC timestamps (avoid naive datetime issues, DB timezone mismatches, and deprecation warnings).

## Change shipped
- **Stripe webhook idempotency:** set `ProcessedWebhookEventModel.processed_at` with `datetime.now(UTC)` instead of `datetime.utcnow()`.
- Updated import in `src/jiraflow/api/routes/webhooks.py` to include `UTC`.

## Files changed
- `src/jiraflow/api/routes/webhooks.py`

## Tests
- `pytest` could not run in this environment due to missing `pytest_asyncio` (ModuleNotFoundError from `tests/conftest.py`).
- Ran: `python3 -m compileall -q src/jiraflow/api/routes/webhooks.py` (pass).

## Commit
- `e1e2fd0` — "Use timezone-aware UTC timestamp for Stripe webhook idempotency"

## Notes / Impact
- Prevents storing naive timestamps for Stripe webhook processing, which can cause subtle bugs when comparing timestamps, serializing, or writing to timezone-aware DB columns.
