# 15-Minute Sprint — JiraFlow (2026-02-10 23:45 EST)

## Focus
Checkout conversion hardening: accept common shorthand billing interval aliases from clients.

## Shipped
- Updated billing interval normalization in `src/jiraflow/api/routes/billing.py`
  - Added `mo` -> `monthly`
  - Added `yr` -> `annual`
- Added API-level request model tests in `tests/api/test_billing.py`
  - `test_checkout_request_accepts_short_monthly_alias`
  - `test_subscription_request_accepts_short_annual_alias`

## Why this matters
Small frontend/client input inconsistencies no longer break checkout/subscription creation. This reduces avoidable 422 errors in billing flow and protects conversion.

## Validation
- Ran: `pytest tests/api/test_billing.py -q`
- Result: **23 passed**

## Commit
- `2b243ba` — `billing: accept short mo/yr interval aliases in checkout requests`
