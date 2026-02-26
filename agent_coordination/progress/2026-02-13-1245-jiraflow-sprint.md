# JiraFlow 15-minute sprint — 2026-02-13 12:45 (ET)

## Goal
Fix Stripe Checkout session creation so that when no existing Stripe customer id is provided, Stripe is instructed to create a Customer record.

## Change shipped
- **BillingService.create_checkout_session** now sets `customer_creation="always"` when `customer_id is None`.
  - This matches expected test behavior and prevents “subscription created but no customer record” reconciliation issues.

## Tests
- Ran: `uv run pytest -q tests/billing/test_service.py::TestCheckoutSession::test_create_checkout_session_no_customer`
- Result: **PASS**

## Commit
- `863e11e` — `billing: ensure Stripe Checkout creates customer when none provided`

## Notes / Follow-ups
- Full suite currently has other failures (workflows router empty-path error, missing `mocker` fixture/pytest-mock, BillingSettings validation), but out of scope for this 15-minute sprint.
