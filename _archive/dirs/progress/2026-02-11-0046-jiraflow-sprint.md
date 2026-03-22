# JiraFlow 15-Minute Sprint — 2026-02-11 00:46 EST

## Task Chosen
Fix billing interval detection for Stripe subscriptions so annual customers are reliably recognized even when Stripe price IDs are opaque (live IDs like `price_1ABC...` do not contain `annual`).

## Why This Matters
Revenue-impacting UX/accounting correctness:
- Prevents annual subscribers from being shown as monthly in `/api/v1/billing/subscription`
- Avoids downstream confusion in plan display and billing state
- Hardens behavior for real production Stripe IDs

## Changes Shipped
1. **Code fix**
   - File: `src/jiraflow/api/routes/billing.py`
   - Replaced brittle string check (`"annual" in price.id`) with `_resolve_billing_interval_from_subscription(stripe_sub)`
   - Now uses Stripe recurring metadata (`recurring.interval`) instead of price ID naming assumptions

2. **Regression test added**
   - File: `tests/test_subscription_flows.py`
   - New test: `test_get_subscription_uses_recurring_interval_not_price_id_substring`
   - Verifies annual interval is correctly returned when price ID is opaque but recurring interval is `year`

## Validation
Ran:
```bash
source .venv/bin/activate && pytest -q tests/test_subscription_flows.py -k "get_subscription_uses_recurring_interval_not_price_id_substring or preserves_annual_interval"
```
Result: **2 passed**

## Commit
- **2c354c5** — `billing: infer annual interval from Stripe recurring metadata`
