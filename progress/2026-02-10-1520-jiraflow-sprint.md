# JiraFlow 15-min Sprint — 2026-02-10 15:20 (ET)

## Goal
Prevent double-processing of Stripe webhook events (retries/race conditions) to avoid duplicate subscription/billing state transitions.

## What shipped
1) **Stripe webhook idempotency** in `src/jiraflow/api/routes/webhooks.py`:
- Persist processed `event_id` via `ProcessedWebhookEventModel`.
- Short-circuit when the same `event_id` is received again.
- Handle race conditions by catching `IntegrityError` on `flush()`.
- Commit DB transaction after processing.

2) **Tests** in `tests/api/test_webhooks.py`:
- Updated existing Stripe subscription-created test to mock idempotency query.
- Added new test `test_stripe_webhook_duplicate_event_id` asserting:
  - endpoint returns `{"status": "duplicate"}`
  - handler is not called.

3) **Dev env fix**: added missing runtime dep `greenlet>=3.0.0` to `pyproject.toml` (required for SQLAlchemy async engine in tests).

## Commands / verification
Ran targeted test (with dummy Stripe env vars to satisfy settings validation):

```bash
BILLING_STRIPE_PUBLISHABLE_KEY=pk_test_dummy \
BILLING_STRIPE_WEBHOOK_SECRET=whsec_dummy \
uv run --extra dev pytest -q \
  tests/api/test_webhooks.py::TestStripeWebhook::test_stripe_webhook_duplicate_event_id
```

## Commit
- `4032ef9` — **Add Stripe webhook idempotency + duplicate-event tests**

## Notes / follow-ups
- Consider adding `organization_id` to `ProcessedWebhookEventModel` rows (available in parsed Stripe metadata) for easier auditing.
- Extend idempotency to cover other webhook sources if needed.
