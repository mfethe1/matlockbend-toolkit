# JiraFlow 15-Min Sprint — 2026-02-12 01:45 EST

## Objective
Enable seat-based self-serve checkout via external Stripe route so Team plan customers can purchase multiple seats in one checkout flow.

## Changes Shipped
- Updated `backend/app/api/stripe_routes.py`:
  - Added `quantity` query param to `/api/stripe/create-checkout-session`.
  - Enforced bounds via FastAPI validation (`ge=1`, `le=500`).
  - Passed `quantity` through to `BillingService.create_checkout_session(...)`.
  - Added `quantity` to structured error logging context.

- Updated tests in `tests/api/test_stripe_routes.py`:
  - Added `test_create_checkout_session_passes_quantity_to_billing_service`.
  - Confirms `quantity` is forwarded correctly (`quantity=12`) and route succeeds.

## Validation
Ran:
```bash
uv run pytest -q tests/api/test_stripe_routes.py
```
Result: **8 passed**.

## Impact
- Immediate revenue-path improvement for Team plan checkout:
  - Supports buying multiple seats in one flow.
  - Reduces friction for larger self-serve customers.
