# JiraFlow 15-min sprint (2026-02-10 17:45 ET)

## Goal
Fix/configure billing plan overrides so runtime plan table matches env/config.

## Shipped
- Updated `apply_plan_overrides()` to:
  - Apply `BILLING_STRIPE_PRICE_FREE_MONTHLY` to the Free plan.
  - Recompute `price_annual` as **10× monthly** whenever a monthly price override is provided (Starter/Pro/Team), keeping annual pricing consistent with the “2 months free” discount.
- Added unit test covering free price ID override + annual recompute.

## Tests
- `pytest -q tests/billing/test_plan_overrides.py`

## Commit
- `91993a2` billing: apply config overrides to free price + recompute annual
