# 15-Minute Coding Sprint — JiraFlow

**Timestamp:** 2026-02-11 20:46 America/Indianapolis  
**Project:** JiraFlow (`jira_agent_local`)  
**Focus:** Billing correctness / subscription interval classification

## Task Chosen
Fix a billing interval classification edge case in Stripe subscription parsing that could incorrectly label multi-year subscriptions as annual.

## What I Shipped
Updated `_resolve_billing_interval_from_subscription()` in:
- `src/jiraflow/api/routes/billing.py`

### Change
- Before: any `interval="year"` was treated as `ANNUAL`.
- After: only `interval="year"` with `interval_count==1` is treated as `ANNUAL`.
- Multi-year yearly cadences (e.g. every 2 years) now correctly fall back to `MONTHLY` in this binary interval model.

## Tests Added
In `tests/test_billing.py`:
- Added `test_resolve_billing_interval_treats_multi_year_yearly_as_monthly`

## Test Run
Attempted:
```bash
pytest -q tests/test_billing.py -k "resolve_billing_interval"
```
Blocked by environment dependency:
- `ModuleNotFoundError: No module named 'pytest_asyncio'`

## Commit
- **SHA:** `4fc10da`
- **Message:** `fix(billing): avoid misclassifying multi-year Stripe year intervals`

## Impact
Improves subscription state correctness for edge-case Stripe price cadences, reducing risk of incorrect billing interval handling in downstream update/cancel/reactivation flows.
