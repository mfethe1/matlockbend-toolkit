# JiraFlow 15-Minute Sprint (2026-02-11 20:16 EST)

## Task Chosen
Prevent misleading annual savings in billing plan API when annual price is not configured (0).

## Why this matters
Pricing-table trust impacts conversion. Showing "100% savings" from a missing annual price is misleading and can hurt revenue credibility.

## What I shipped
- Updated `list_plans` in `src/jiraflow/api/routes/billing.py`
  - Only calculates `annual_savings_amount` and `annual_savings_percent` when `price_annual > 0`.
  - Returns zero savings when annual pricing is unavailable.
- Updated tests in `tests/test_billing.py`
  - Adjusted expected savings logic for the new rule.
  - Added regression test: `test_list_plans_does_not_show_fake_annual_savings_when_annual_price_missing`.

## Test run
```bash
./.venv/bin/pytest -q \
  tests/test_billing.py::test_list_plans_returns_visible_plans_in_sort_order \
  tests/test_billing.py::test_list_plans_does_not_show_fake_annual_savings_when_annual_price_missing
```
Result: **2 passed**.

## Commit
- `f317a38`
- Message: `billing: avoid fake annual savings when annual pricing is unavailable`
