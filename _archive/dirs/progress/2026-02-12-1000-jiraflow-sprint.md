# JiraFlow — 15-min sprint (2026-02-12 10:00 ET)

## Goal
Prevent lost conversions when Stripe emits `customer.subscription.created` without our `organization_id` metadata by adding reconciliation fallbacks.

## Shipped
- Enhanced `handle_subscription_created` to resolve the organization via:
  1) `organization_id` (when present/valid)
  2) Stripe `customer_id` (`OrganizationModel.stripe_customer_id`)
  3) existing `subscription_id` (retry/idempotency cases)
- Updated API route to pass through `organization_id=None` instead of an empty string.
- Added test coverage for both fallback and "happy path" behaviors.

## Tests
- `uv run pytest -q tests/billing/test_webhooks_fallbacks.py`

## Commit
- `8da4ca1` — Fix Stripe subscription.created org reconciliation
