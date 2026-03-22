# 15-Min Sprint — JiraFlow

## Task Chosen
Harden subscription creation input validation to prevent zero-seat subscriptions from reaching Stripe.

## Why this matters
This is a revenue-protection guardrail: invalid quantities can create failed/broken billing flows and support churn.

## Changes Shipped
1. **API validation update**
   - File: `src/jiraflow/api/routes/billing.py`
   - `CreateSubscriptionRequest.quantity` changed from unbounded `int = 1` to `Field(default=1, ge=1)`.

2. **Regression test added**
   - File: `tests/test_subscription_flows.py`
   - New test: `test_create_subscription_rejects_zero_quantity`
   - Verifies:
     - request with `quantity=0` returns HTTP 422
     - Stripe subscription creation is **not** called

## Verification
Ran:
```bash
.venv/bin/pytest -q tests/test_subscription_flows.py -k "create_subscription"
```
Result: **2 passed** (including new negative-path test).

## Commit
`fix(billing): reject zero-seat subscriptions at API boundary`
