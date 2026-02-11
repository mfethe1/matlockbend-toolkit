# JiraFlow 15-Minute Sprint — 2026-02-11 05:31 EST

## Task Chosen
Block invalid self-serve checkout attempts for the Enterprise plan in external Stripe checkout route.

## Why This Matters
Enterprise is sales-led, not self-serve. Letting Enterprise go through checkout produced avoidable backend errors and a poor conversion path. This makes intent explicit and routes prospects correctly.

## Changes Shipped
1. **Route guard added** in `backend/app/api/stripe_routes.py`
   - `tier=enterprise` now returns:
     - HTTP 400
     - `"Enterprise plan requires sales contact"`
2. **Test coverage added** in `tests/api/test_stripe_routes.py`
   - New test: `test_create_checkout_session_enterprise_requires_sales_contact`
   - Verifies route blocks enterprise checkout before calling billing service.

## Validation
Ran:
```bash
source .venv/bin/activate && pytest -q tests/api/test_stripe_routes.py
```
Result: **4 passed**

## Commit
`02e07a9` — `billing: block enterprise self-serve checkout with explicit 400`

## Sprint Outcome
Concrete billing-path hardening shipped with test coverage and clean commit. Reduces checkout noise and aligns enterprise conversion with sales workflow.
