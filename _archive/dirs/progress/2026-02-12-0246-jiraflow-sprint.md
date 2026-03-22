# 15-Minute Sprint — JiraFlow

**Time:** 2026-02-12 02:46 (America/Indianapolis)
**Focus:** Stripe checkout webhook resilience for subscription activation

## Task Chosen
Improve checkout webhook parsing so successful checkouts can still be linked to an org when metadata or customer ID is incomplete.

## What I shipped
1. **Added checkout customer email extraction** in `BillingService.handle_webhook()`:
   - Reads `customer_details.email` first
   - Falls back to `customer_email`
2. **Passed `customer_email` through webhook route processing** to `handle_checkout_session_completed()` for downstream org reconciliation.
3. **Added test coverage**:
   - `test_handle_checkout_session_completed_extracts_customer_email_from_customer_details`

## Files Changed
- `src/jiraflow/billing/service.py`
- `src/jiraflow/api/routes/webhooks.py`
- `tests/billing/test_service.py`

## Validation
Ran targeted tests in project venv:

```bash
./.venv/bin/pytest -q tests/billing/test_service.py -k "checkout_session_completed_extracts_customer_email_from_customer_details or checkout_session_completed_missing_customer_defaults_empty"
```

Result: **2 passed**

## Impact
Higher webhook recovery rate for paid checkout events where Stripe payload shape varies, reducing risk of “paid but not activated” subscription states.
