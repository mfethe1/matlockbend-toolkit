# JiraFlow 15-Minute Sprint — 2026-02-11 00:01 EST

## Focus
**Project:** JiraFlow  
**Task:** Fix subscription plan upgrade behavior to preserve annual billing interval (revenue-critical billing correctness).

## Problem
When updating a subscription plan via `PATCH /api/v1/billing/subscription`, the route always selected the **monthly** Stripe price ID, even if the org was on an annual plan. This could incorrectly downgrade annual customers to monthly pricing during plan changes.

## Shipped
### Code changes
- Added `_resolve_billing_interval_from_subscription()` in:
  - `src/jiraflow/api/routes/billing.py`
- Updated `update_subscription()` route to:
  - infer current billing interval from Stripe subscription item price recurring interval
  - choose target price ID based on inferred interval (`monthly` vs `annual`)
  - return accurate `billing_interval` in response instead of hardcoded monthly

### Test coverage
- Added test:
  - `test_update_subscription_plan_preserves_annual_interval`
  - File: `tests/test_subscription_flows.py`
- Verifies:
  - annual interval is preserved during plan change
  - annual Stripe price ID is used for subscription modify call

## Validation
Ran targeted tests:
```bash
pytest -q tests/test_subscription_flows.py -k "update_subscription_plan"
```
Result: **2 passed**

## Commit
- `6161487` — `billing: preserve annual interval when changing subscription plan`

## Impact
- Prevents accidental annual→monthly billing drift during upgrades.
- Protects ARR and reduces billing support risk during live customer plan migrations.
