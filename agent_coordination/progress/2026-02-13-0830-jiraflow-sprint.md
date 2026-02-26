# JiraFlow — 15-min sprint (2026-02-13 08:30 ET)

## Goal
Unblock local test runs + fix failing billing test.

## What I shipped
1) **Added missing dev dependency**: `pytest-asyncio`
   - Previously `pytest` failed to even start due to `ModuleNotFoundError: pytest_asyncio`.

2) **Fixed Stripe checkout session creation** when no existing Stripe customer is provided
   - `BillingService.create_checkout_session(...)` now sets `customer_creation="always"` when `customer_id is None`.
   - This matches expectations in `tests/billing/test_service.py`.

## Verification
- `uv run pytest -q tests/billing/test_service.py` → **27 passed**

## Commit
- `c2a50f1` — `test: add pytest-asyncio + fix Stripe checkout customer_creation`

## Notes / follow-ups
- Full suite previously ran in ~46s with only this one failure; should now be green.
- Consider adding a short comment/link to Stripe docs for `customer_creation` behavior if it ever changes.
