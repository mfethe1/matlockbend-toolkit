# JiraFlow 15-min sprint — 2026-02-13 17:32

## Goal
Add basic DoS protection to Stripe webhook endpoint by rejecting oversized payloads.

## Change shipped
- Added a **1MB request-body limit** to `POST /api/v1/webhooks/stripe`.
  - Returns **HTTP 413** with message `Webhook payload exceeds 1MB limit`.
  - Logs `stripe_webhook_payload_too_large` with the size.
- Added unit test `test_stripe_webhook_payload_too_large` asserting 413.

## Files changed
- `src/jiraflow/api/routes/webhooks.py`
- `tests/api/test_webhooks.py`

## Tests
Attempted to run:
- `pytest -q tests/api/test_webhooks.py::TestStripeWebhook::test_stripe_webhook_payload_too_large`

Blocked on local environment missing `pytest_asyncio` (system python is PEP668 externally-managed, venv not currently set up on this host).

## Commit
- `bd97788` — "Add 1MB payload limit to Stripe webhook"
