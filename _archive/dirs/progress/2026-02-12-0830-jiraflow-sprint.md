# JiraFlow — 15-min sprint (2026-02-12 08:30 ET)

## Goal
Add regression coverage for Stripe `checkout.session.completed` webhook fallback behavior so we don’t lose activations when Stripe drops metadata/customer_id.

## Shipped
- Added async tests for `handle_checkout_session_completed`:
  - Falls back to resolving org by `customer_email` via organization membership.
  - Does **not** overwrite an existing `stripe_customer_id` when webhook provides blank `customer_id`.

## Tests
- `uv run --group dev pytest -q tests/test_billing_webhooks_checkout_fallback.py`

## Commit
- `test(billing): cover checkout webhook fallbacks`
- sha: `e2579e7`

## Notes
This locks in the revenue-critical behavior that prevents “successful Stripe checkout but org never activated” failures when webhook payloads are missing expected metadata.
