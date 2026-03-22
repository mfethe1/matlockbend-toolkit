# 15-Minute Sprint — JiraFlow (2026-02-11 05:01 EST)

## Objective
Harden Stripe webhook parsing in billing flow to prevent metadata-shape crashes during subscription/checkout events.

## Change Shipped
Implemented defensive metadata parsing in `BillingService.handle_webhook`:

- Added `_safe_metadata()` helper to normalize metadata to `{}` when missing/malformed
- Updated `customer.subscription.created` to safely read `organization_id`
- Updated `customer.subscription.deleted` to safely read `organization_id`
- Updated `checkout.session.completed` metadata fallback chain to ignore non-dict payloads

### Why this matters
Revenue-impacting webhook events can arrive with variant payload shapes across Stripe API versions/replays. This removes a crash class that could block subscription activation/downgrade bookkeeping.

## Tests Added
File: `tests/billing/test_service.py`

1. `test_handle_subscription_created_missing_metadata_defaults_to_none`
   - Verifies no crash when `metadata` is absent in subscription.created
2. `test_handle_checkout_completed_ignores_non_dict_metadata`
   - Verifies malformed metadata (string) is normalized to `{}`

## Test Run
```bash
.venv/bin/pytest -q tests/billing/test_service.py -k "subscription_created_missing_metadata_defaults_to_none or checkout_completed_ignores_non_dict_metadata or checkout_session_completed_missing_customer_defaults_empty"
```

Result: **3 passed**

## Commit
- Repo: `jira_agent_local`
- Commit: `fd7d902`
- Message: `billing: harden webhook metadata parsing for Stripe events`
