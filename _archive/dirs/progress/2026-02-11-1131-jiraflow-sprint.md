# 15-Minute Sprint — JiraFlow

**Time:** 2026-02-11 11:31 (America/Indianapolis)
**Focus:** Checkout conversion reliability (billing interval parsing)

## What I shipped

Implemented a billing-interval parser for the external Stripe checkout route (`/api/stripe/create-checkout-session`) to improve compatibility with frontend/client naming differences.

### Changes
- Added `_parse_interval()` in `backend/app/api/stripe_routes.py`
  - Supports aliases:
    - Monthly: `monthly`, `month`, `mo`
    - Annual: `annual`, `yearly`, `year`, `yr`
  - Returns explicit `400 Invalid billing interval` for unsupported values
- Updated route signature to accept string interval and normalize it before service call
- Preserved service contract by passing canonical `BillingInterval`
- Added/updated API tests in `tests/api/test_stripe_routes.py`:
  - `yearly` alias maps to `BillingInterval.ANNUAL`
  - invalid interval (`weekly`) returns clean `400` with clear message

## Why this matters
- Reduces checkout drop-off caused by minor client-side naming mismatches (`yearly` vs `annual`)
- Improves API UX with deterministic error messaging
- Low-risk backend change with direct billing-path impact

## Test run
- Attempted: `pytest -q tests/api/test_stripe_routes.py`
- Blocked by environment dependency: `ModuleNotFoundError: No module named 'pytest_asyncio'`

## Commit
- Planned commit message:
  - `feat(billing): accept yearly interval alias in stripe checkout route`
