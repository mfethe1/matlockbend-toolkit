# JiraFlow 15-Minute Sprint — 2026-02-11 03:46 EST

## Objective
Prevent billing misclassification that can impact revenue analytics and upgrade/downgrade logic.

## Task Chosen
**Fix billing interval detection for Stripe subscriptions** so annual plans configured as `interval=month` + `interval_count=12` are treated as annual.

## What I Shipped
### Code
- Updated `src/jiraflow/api/routes/billing.py`
  - Enhanced `_resolve_billing_interval_from_subscription()`:
    - Reads both `recurring.interval` and `recurring.interval_count`
    - Classifies as `BillingInterval.ANNUAL` when:
      - `interval == "year"` OR
      - `interval == "month"` and `interval_count >= 12`
    - Preserves safe fallback to monthly when Stripe payload is incomplete/malformed

### Tests
- Updated `tests/test_billing.py`
  - Added coverage for:
    1. Native yearly interval -> annual
    2. 12-month interval -> annual
    3. Missing subscription data -> monthly fallback

## Validation
- Ran: `.venv/bin/pytest -q tests/test_billing.py`
- Result: **13 passed**

## Commit
- `b4aaee1`
- Message: `billing: classify 12-month Stripe intervals as annual`

## Impact
- Reduces risk of annual customers being incorrectly marked as monthly in API responses and billing-related flows.
- Improves correctness for Stripe configurations that represent annual pricing as 12-month recurrences.
