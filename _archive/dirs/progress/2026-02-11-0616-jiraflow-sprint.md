# JiraFlow 15-Minute Sprint — 2026-02-11 06:16 EST

## Task Chosen
Harden Stripe checkout redirect URL validation to prevent malformed/unsafe redirect URLs from entering billing flow.

## Why This Matters
Checkout reliability + security directly impact conversion. Invalid redirect URLs can break paid signups or introduce credential leakage risk.

## What I Shipped
### 1) API-layer hardening (`CreateCheckoutRequest`)
- File: `src/jiraflow/api/routes/billing.py`
- Added explicit rejection for URLs containing embedded whitespace/control characters.
- Existing checks (absolute URL, https outside localhost, no credentials) remain in place.

### 2) Service-layer hardening (`BillingService._validate_checkout_url`)
- File: `src/jiraflow/billing/service.py`
- Added:
  - Reject embedded whitespace/control characters
  - Reject credentialed URLs (`user:pass@host`)
  - Allow `::1` as localhost for HTTP dev use parity
- Keeps URL trimming behavior for benign leading/trailing whitespace.

### 3) Tests added
- File: `tests/test_billing.py`
  - `test_create_checkout_model_rejects_internal_whitespace_in_urls`
- File: `tests/billing/test_service.py`
  - `test_create_checkout_session_rejects_urls_with_embedded_credentials`

## Test Run
Command:
```bash
.venv/bin/pytest -q \
  tests/test_billing.py::test_create_checkout_model_rejects_internal_whitespace_in_urls \
  tests/billing/test_service.py::TestCheckoutSession::test_create_checkout_session_rejects_urls_with_embedded_credentials
```
Result: **2 passed**

## Commit
- SHA: `1001e5c`
- Message: `harden checkout redirect URL validation for billing`

## Next Quick Win
Add a shared URL validation utility used by both API request models and billing service to prevent drift over time.
