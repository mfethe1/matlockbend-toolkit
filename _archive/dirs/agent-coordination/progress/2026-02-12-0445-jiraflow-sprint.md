# JiraFlow 15-minute sprint — 2026-02-12 04:45 (ET)

## Goal
Add fail-fast validation for common Stripe credential copy/paste mistakes.

## Changes shipped
- Added Stripe credential format sanity checks in `BillingSettings.validate_stripe_config()`:
  - Secret key must start with `sk_`
  - Publishable key must start with `pk_`
  - Webhook secret must start with `whsec_`
- Added unit test coverage for invalid formats.

## Why this matters
Prevents silent misconfiguration (wrong key type in wrong field) that can break checkout/webhooks and waste deploy/debug time.

## Tests
- Attempted: `pytest -q tests/core/test_billing_settings_validation.py`
- Result: could not run because local environment is missing `pytest_asyncio` (ModuleNotFoundError while importing `tests/conftest.py`).

## Git
- Commit: `d7c8fc7` — "Validate Stripe key formats in billing settings"

## Files
- `src/jiraflow/core/config.py`
- `tests/core/test_billing_settings_validation.py`
