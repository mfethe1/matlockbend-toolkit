# JiraFlow 15-minute sprint — 2026-02-10 16:32

## Goal
Unblock running unit tests locally by making backend Stripe config validation less brittle.

## Change shipped
- **BillingSettings** no longer requires `BILLING_STRIPE_PUBLISHABLE_KEY` (frontend-only) when validating backend/server-side Stripe settings.
- Validation now only hard-fails when **server-side** Stripe is implied (secret key / webhook secret), and then only requires:
  - `BILLING_STRIPE_SECRET_KEY`
  - `BILLING_STRIPE_WEBHOOK_SECRET`
- Added regression tests:
  - publishable key optional
  - webhook secret required if secret key present
- Stopped tracking `.coverage` and added it to `.gitignore`.

## Tests
- `uv run pytest -q tests/core/test_config_billing_settings.py`

## Commit
- `0767f8d` — Relax billing settings validation (publishable key optional)
