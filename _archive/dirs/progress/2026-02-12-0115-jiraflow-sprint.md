# JiraFlow 15-Min Sprint — 2026-02-12 01:15 EST

## Objective
Harden billing redirect security on a revenue-critical flow by enforcing strict URL validation on Stripe Billing Portal return URLs (previously unvalidated).

## What I shipped
- Added shared validator: `_validate_public_redirect_url()` in `src/jiraflow/api/routes/billing.py`
- Reused validator in `CreateCheckoutRequest` URL validation (de-duplicated logic)
- Applied same validation to `GET /api/v1/billing/portal` `return_url`
- Added explicit `HTTP 422` handling for invalid portal redirect URLs

## Why this matters
- Prevents unsafe redirect targets (non-HTTPS outside localhost, credentialed URLs, fragments, whitespace/control confusion)
- Aligns billing portal security posture with checkout flow
- Reduces risk in customer billing/account management UX

## Tests
Ran:
- `uv run pytest tests/test_billing.py -q`

Result:
- **32 passed**

Added coverage for:
- `_validate_public_redirect_url()` accepting safe URLs and localhost HTTP
- rejecting unsafe URL variants (plain HTTP external, embedded creds, fragments, internal whitespace)

## Commit
- `03951de`
- `billing: validate portal return_url with checkout-grade safety checks`
