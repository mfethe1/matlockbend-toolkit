# JiraFlow Sprint — 2026-02-10 17:22

## Goal
Fix missing Stripe price wiring for the **Free** plan.

## What I shipped
- Updated `apply_plan_overrides()` to apply `BILLING_STRIPE_PRICE_FREE_MONTHLY` to the Free plan’s `stripe_price_id_monthly`.
- Added unit test to ensure the Free plan override is applied.

## Files changed
- `src/jiraflow/billing/models.py`
- `tests/billing/test_models.py`

## Tests
- Not run here (local environment lacked pytest; `uv run pytest` was stalling).

## Commit
- `d083169` — `Fix: apply Stripe price override for Free plan`
