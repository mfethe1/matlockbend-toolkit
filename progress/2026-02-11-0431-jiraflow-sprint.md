# 15-Minute Sprint — JiraFlow (2026-02-11 04:31 EST)

## Task Chosen
Harden checkout conversion path by normalizing redirect URLs before Stripe session creation.

## Why This Matters
Revenue-critical checkout requests can fail if frontend/backend passes valid URLs with leading/trailing whitespace (common in config/env/user-input flows). This sprint removes that fragility.

## Changes Shipped
- Updated `BillingService._validate_checkout_url` to:
  - trim surrounding whitespace
  - return normalized URL string
- Updated `create_checkout_session` to use normalized `success_url` and `cancel_url` in Stripe payload.
- Added regression test coverage:
  - `test_create_checkout_session_strips_whitespace_from_urls`

## Files
- `src/jiraflow/billing/service.py`
- `tests/billing/test_service.py`

## Verification
Executed:
```bash
.venv/bin/pytest -q tests/billing/test_service.py -k "checkout_session"
```
Result: **13 passed** (checkout-session subset)

## Commit
`ce8e7c1` — `billing: normalize checkout redirect URLs before Stripe session create`

## Impact
- Prevents avoidable checkout failures from whitespace-padded URLs.
- Improves billing path reliability and protects conversion during outreach/launch.
