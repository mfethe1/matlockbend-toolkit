# 15-Minute Sprint — JiraFlow Billing API

- **Time:** 2026-02-11 02:01 (America/Indianapolis)
- **Project:** JiraFlow
- **Focus:** Revenue-critical billing subscription response correctness

## Task Chosen
Fix billing interval handling for subscription lifecycle endpoints so annual subscribers are not incorrectly reported as monthly, and prevent runtime failure in reactivation flow.

## What I shipped
1. **Fixed `cancel_subscription` response interval**
   - Replaced hardcoded `BillingInterval.MONTHLY` with inferred value from Stripe subscription item recurring interval.
2. **Fixed `reactivate_subscription` runtime bug**
   - Added missing `billing_interval` assignment before response construction (previously referenced an undefined variable).
3. **Added regression coverage**
   - Updated subscription flow tests to assert annual interval is returned for:
     - `/billing/subscription/cancel`
     - `/billing/subscription/reactivate`

## Files changed
- `src/jiraflow/api/routes/billing.py`
- `tests/test_subscription_flows.py`

## Test run
```bash
uv run pytest -q tests/test_subscription_flows.py::test_cancel_subscription_at_period_end tests/test_subscription_flows.py::test_reactivate_subscription
```

Result: **2 passed**

## Impact
- Prevents billing UI/API mismatches for annual customers during cancel/reactivate flows.
- Removes a potential NameError in production reactivation endpoint.
- Reduces churn/confusion risk in subscription management (direct revenue path hardening).
