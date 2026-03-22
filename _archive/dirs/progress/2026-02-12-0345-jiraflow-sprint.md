# JiraFlow 15-Min Sprint (2026-02-12 03:45 EST)

## Task Chosen
Harden Stripe checkout webhook recovery to prevent missed subscription activations on webhook retries.

## Why This Matters
Revenue protection: retry webhooks sometimes arrive with missing metadata/customer_id. Without robust fallback, paid subscriptions may not activate in-app.

## Changes Shipped
- Added fallback lookup in `handle_checkout_session_completed`:
  - Existing behavior: org lookup by metadata org_id -> customer_id -> customer_email
  - New behavior: metadata org_id -> customer_id -> **subscription_id** -> customer_email
- This recovers successful Stripe checkouts when only `subscription_id` is reliably present on retried deliveries.

## Tests
Ran targeted billing checkout webhook tests:

```bash
.venv/bin/pytest -q tests/billing/test_billing_integration.py -k checkout_completed
```

Result: **7 passed**

## Commit
- `cb735bd`
- Message: `billing: recover checkout retries via subscription-id fallback`

## Files
- `src/jiraflow/billing/webhooks.py`
- `tests/billing/test_billing_integration.py`
