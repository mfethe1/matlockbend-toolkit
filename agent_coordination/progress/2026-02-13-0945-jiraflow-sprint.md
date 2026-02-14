# JiraFlow 15-Minute Sprint (2026-02-13 09:45 ET)

## Goal
Add a concrete, revenue-adjacent hardening improvement to reduce webhook risk in production.

## Change shipped
**Stripe webhook now enforces a 1MB request body limit** (matching the other webhook endpoints) and logs payload size.

- File: `src/jiraflow/api/routes/webhooks.py`
- Behavior:
  - If `len(body) > 1_048_576` → return **413 Request Entity Too Large**
  - Log: `stripe_webhook_payload_too_large` with `size`

## Tests
Added a unit test to ensure oversized Stripe payloads fail fast (and do not instantiate BillingService).

- File: `tests/api/test_webhooks.py`
- Test: `TestStripeWebhook.test_stripe_webhook_payload_too_large`
- Command:
  - `uv run pytest -q tests/api/test_webhooks.py::TestStripeWebhook::test_stripe_webhook_payload_too_large`

## Commit
- `fix(webhooks): enforce 1MB limit on Stripe webhook`

## Notes / Follow-ups
- FastAPI warns that `HTTP_413_REQUEST_ENTITY_TOO_LARGE` is deprecated in favor of `HTTP_413_CONTENT_TOO_LARGE`. Consider updating across all webhook endpoints for consistency.
