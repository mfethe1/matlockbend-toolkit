# JiraFlow 15-min Sprint — 2026-02-13 15:30 ET

## Goal
Harden Stripe webhook idempotency handling to avoid leaving DB sessions in a broken state during rare duplicate-delivery races.

## Change shipped
- **Fix:** When inserting `ProcessedWebhookEventModel` and `session.flush()` hits an `IntegrityError` (duplicate event id race), we now **`rollback()` the session** before returning `{status: "duplicate"}`.
  - Prevents the session from remaining in an error state (which can cause downstream failures / noisy logs).
- **Test:** Added `test_stripe_webhook_duplicate_event_id_race_rolls_back` asserting:
  - handler returns `duplicate`
  - `rollback()` is called exactly once
  - downstream billing handler is not invoked

## Files
- `src/jiraflow/api/routes/webhooks.py`
- `tests/api/test_webhooks.py`

## Tests
- `uv run pytest -q tests/api/test_webhooks.py -k race_rolls_back`

## Commit
- `c69f0e6` — Fix Stripe webhook idempotency race by rolling back session
