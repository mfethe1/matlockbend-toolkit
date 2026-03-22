# JiraFlow 15-min Sprint — 2026-02-10 20:45 (America/Indianapolis)

## Goal
Make Stripe checkout sessions more configurable by allowing the API caller to set the trial length (instead of hardcoding 14 days).

## What shipped
- **BillingService.create_checkout_session** now accepts `trial_days: int = 14` and passes it to Stripe via `subscription_data.trial_period_days` when `trial_days > 0`.
- **API** `/api/v1/billing/checkout` request schema now supports optional `trial_days` (default 14) and forwards it to the service.
- Added unit test ensuring `trial_days` is respected in the Stripe Checkout params.

## Tests
- Could not run pytest in this environment due to missing `pytest_asyncio` in the global Python used by `pytest`.
- Ran `python3 -m compileall` on changed files to ensure syntax correctness.

## Commit
- `2cde7a1` — `billing: allow configurable trial_days for Stripe checkout sessions`

## Notes / Next
- If we want CI to catch this, ensure local dev/CI installs `pytest-asyncio` (it’s required by `tests/conftest.py`).
