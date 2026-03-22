# JiraFlow 15-min sprint (2026-02-12 08:47 ET)

## Goal
Expose Stripe price IDs in the public billing plans response so the frontend/admin tooling can debug pricing configuration without hardcoding IDs.

## Change
- Added `stripe_price_id_monthly` + `stripe_price_id_annual` (nullable) to `PlanResponse`
- Populated those fields in `GET /api/v1/billing/plans`
- Added a small test to assert both keys exist in the response

## Tests
- `uv run pytest -q tests/api/test_billing.py::TestPlansEndpoint` (4 passed)

## Commit
- `2604ef6` — Expose Stripe price IDs in billing plans response
