# JiraFlow 15-minute sprint — 2026-02-12 21:16 (America/Indianapolis)

## Goal
Harden Stripe webhook handling so missing `Stripe-Signature` returns a clear **400** (not FastAPI 422 validation error). This improves reliability/debuggability for billing events.

## Change
- Updated `POST /api/v1/webhooks/stripe` route to accept `Stripe-Signature` as optional header and explicitly return:
  - `400 {"detail": "Missing Stripe-Signature header"}` when missing.

## Tests
- Added/ran unit test covering missing header.
- Command:
  - `pytest -q tests/api/test_webhooks.py::TestStripeWebhook`

## Commit
- `95e5400` — Handle missing Stripe-Signature header on webhook

## Files changed
- `src/jiraflow/api/routes/webhooks.py`
- `tests/api/test_webhooks.py`
