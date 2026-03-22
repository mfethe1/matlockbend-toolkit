# JiraFlow 15-min Sprint — 2026-02-13 03:03 (America/Indianapolis)

## Goal
Add concrete automated coverage around Stripe webhook parsing to reduce billing regressions.

## Shipped
- Added async pytest coverage for `BillingService.handle_webhook`:
  - Fails fast when `BILLING_STRIPE_WEBHOOK_SECRET` is missing
  - Validates `checkout.session.completed` parsing, including **metadata fallback** from `subscription_data.metadata`
  - Uses monkeypatch to stub `stripe.Webhook.construct_event` (no network / no real signature required)

## Commands
- `uv run pytest -q tests/test_billing_handle_webhook.py`

## Git
- Commit: `09a9b04` — `test(billing): cover Stripe webhook parsing`

## Notes / Next
- Next quick win would be webhook idempotency using `event_id` (dedupe replayed Stripe events) — would require DB persistence.
