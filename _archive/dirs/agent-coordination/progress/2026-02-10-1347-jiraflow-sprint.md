# JiraFlow 15-min Sprint (2026-02-10 13:45 ET)

## Goal
Add a clear, fast failure path for the external Stripe webhook route when the `Stripe-Signature` header is missing (reduces confusing errors + avoids unnecessary processing).

## Changes Shipped
- **backend/app/api/stripe_routes.py**
  - Added a guard clause: if no signature header is present, return **HTTP 400** with `"Missing Stripe-Signature header"`.
- **tests/api/test_stripe_routes.py**
  - Added a minimal FastAPI app test to verify the new behavior for `POST /api/stripe/webhook`.
- **tests/conftest.py**
  - Added `BILLING_STRIPE_PUBLISHABLE_KEY=pk_test_fake` to satisfy BillingSettings validation during tests.

## Test Run
- `pytest -q tests/api/test_stripe_routes.py`

## Commit
- `2ae93da` — **Fail fast when Stripe-Signature header is missing**
