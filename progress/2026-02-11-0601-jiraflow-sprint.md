# JiraFlow 15-Minute Sprint — 2026-02-11 06:01 EST

## Task Chosen
Harden checkout redirect URL validation in billing to block credentialed URLs (e.g., `https://user:pass@...`) that could leak secrets and create unsafe redirect behavior in Stripe checkout flows.

## Why This Matters
- Checkout is a direct revenue path.
- Prevents insecure redirect URLs from entering billing flow.
- Reduces risk of accidental credential exposure in logs/monitoring and external redirects.

## Changes Shipped
### Code
- Updated `CreateCheckoutRequest` URL validator in:
  - `src/jiraflow/api/routes/billing.py`
- Added explicit rejection for URLs containing `username` or `password` components.

### Tests
- Added model-level validation tests:
  - `tests/test_billing.py`
  - `tests/api/test_billing.py`
- New assertions confirm credentialed URLs are rejected with `ValidationError`.

## Validation Run
```bash
.venv/bin/pytest -q tests/test_billing.py tests/api/test_billing.py
```
Result: **40 passed**

## Commit
- **SHA:** `0e86620`
- **Message:** `Harden checkout redirect URL validation against embedded credentials`

## Next Sprint Candidate
Add equivalent guardrails for billing portal return URLs (if configured dynamically) and add regression tests around URL normalization edge cases (IDN/punycode, encoded `@`, etc.).
