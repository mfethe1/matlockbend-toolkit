# 2026-02-12 04:30 — JiraFlow — 15-min sprint

## Goal
Add regression coverage for Stripe `checkout.session.completed` webhook fallback logic so we don’t lose paid conversions when Stripe drops metadata/customer_id.

## Shipped
- Added new async DB-backed tests:
  - Email+membership fallback lookup activates org even when metadata/customer_id are missing
  - Blank `customer_id` on retries does **not** overwrite persisted `stripe_customer_id`

## Tests
- `uv run pytest -q tests/billing/test_webhooks_fallbacks.py` (2 passed)

## Commit
- `8375818` — `test(billing): cover checkout webhook fallback org resolution`
