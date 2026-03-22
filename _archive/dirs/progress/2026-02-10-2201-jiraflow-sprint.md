# JiraFlow 15-Min Sprint — 2026-02-10 22:01 EST

## Focus
Harden Stripe checkout input validation to prevent bad subscription requests from reaching Stripe (revenue-path reliability).

## Shipped
- Added guardrails in `BillingService.create_checkout_session`:
  - Reject `quantity < 1` with `ValueError("quantity must be at least 1")`
  - Reject `trial_days < 0` with `ValueError("trial_days cannot be negative")`
- Added tests in `tests/billing/test_service.py`:
  - `test_create_checkout_session_rejects_invalid_quantity`
  - `test_create_checkout_session_rejects_negative_trial_days`

## Validation
- Attempted to run checkout-session test subset:
  - `pytest -q tests/billing/test_service.py -k "checkout_session"`
- Blocked locally by missing dependency in environment:
  - `ModuleNotFoundError: No module named 'pytest_asyncio'`

## Impact
- Fails fast on invalid checkout payloads before Stripe API call.
- Reduces noisy Stripe errors and protects conversion path from malformed client inputs.
