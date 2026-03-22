# 15-Minute Sprint — JiraFlow

**Time:** 2026-02-11 01:31 EST  
**Project:** JiraFlow (revenue-critical billing checkout hardening)

## Task Chosen
Prevent invalid checkout payloads from reaching Stripe by validating key billing inputs at API request parsing time.

## What I Shipped
### 1) Added strict request validation on checkout endpoint schema
File: `src/jiraflow/api/routes/billing.py`

- `CreateCheckoutRequest.quantity` now uses `Field(default=1, ge=1)`
- `CreateCheckoutRequest.trial_days` now uses `Field(default=14, ge=0, le=90)`
- Added `Field` import from `pydantic`

**Impact:** Invalid seat counts and trial lengths are rejected early and consistently, reducing bad checkout attempts and preventing malformed data from reaching billing logic/Stripe.

### 2) Added tests for model-level validation
File: `tests/test_billing.py`

- `test_create_checkout_model_rejects_zero_quantity`
- `test_create_checkout_model_rejects_trial_days_above_90`

Also imported:
- `ValidationError`
- `CreateCheckoutRequest`

## Tests Run
```bash
pytest -q tests/test_billing.py::test_create_checkout_model_rejects_zero_quantity \
  tests/test_billing.py::test_create_checkout_model_rejects_trial_days_above_90 \
  tests/test_billing.py::test_create_checkout_accepts_annual_aliases
```

**Result:** 5 passed

## Commit
`b6c0b22` — **billing: enforce checkout quantity/trial bounds at request validation**

## Notes
This is a quick defensive quality win for conversion reliability in checkout flow. Next fast follow-up could map validation errors into cleaner frontend copy for users (e.g., "Seats must be at least 1" / "Trial max is 90 days").
