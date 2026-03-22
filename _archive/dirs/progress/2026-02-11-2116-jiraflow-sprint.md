# 15-Minute Sprint - JiraFlow Billing Checkout Alias

## Task Chosen
Revenue-protection quick win in JiraFlow billing: support `interval=annually` in Stripe checkout route parsing.

## Why This Matters
Some frontends/marketing flows send `annually` instead of `annual`/`yearly`. Without alias support, checkout fails with HTTP 400 and users cannot subscribe.

## Changes Implemented
- Added `annually` alias mapping to `BillingInterval.ANNUAL` in:
  - `backend/app/api/stripe_routes.py`
- Added and hardened route tests in:
  - `tests/api/test_stripe_routes.py`
  - New coverage for `interval=annually`
  - Existing yearly alias tests now patch route settings cleanly to avoid env-dependent failures

## Tests Run
- `.venv/bin/pytest -q tests/api/test_stripe_routes.py`
- Result: **7 passed**

## Git
- Commit: `d37446d`
- Message: `billing: accept 'annually' checkout interval alias`
