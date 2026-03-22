# JiraFlow 15-Minute Sprint — 2026-02-11 04:01 EST

## Task Chosen
Harden Stripe billing interval inference to prevent misclassifying non-annual long-cycle monthly subscriptions as annual.

## Why This Matters
Checkout/subscription display correctness is revenue-critical. Wrong interval labeling can create pricing confusion and billing mismatch risk.

## Changes Shipped
1. **Billing interval inference tightened**
   - File: `jira_agent_local/src/jiraflow/api/routes/billing.py`
   - Updated `_resolve_billing_interval_from_subscription()`:
     - Before: treated any `month` interval with `interval_count >= 12` as annual.
     - After: only treats `interval_count == 12` as annual.
   - Added comment clarifying intent (avoid multi-year monthly misclassification).

2. **Regression test added**
   - File: `jira_agent_local/tests/test_billing.py`
   - New test: `test_resolve_billing_interval_treats_multi_year_monthly_as_monthly`
   - Verifies `interval='month', interval_count=24` resolves to `BillingInterval.MONTHLY`.

## Validation
Ran:

```bash
.venv/bin/pytest -q tests/test_billing.py
```

Result: **14 passed** (all green).

## Commit
Planned commit message:
`fix(billing): avoid misclassifying multi-year monthly Stripe intervals as annual`
