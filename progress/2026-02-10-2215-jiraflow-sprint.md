# JiraFlow 15-Minute Sprint — 2026-02-10 22:15 EST

## Task Chosen
Harden Stripe webhook handlers against invalid `organization_id` UUIDs to prevent runtime exceptions that can break billing event processing.

## Why This Matters (Revenue Impact)
Webhook crashes can block subscription lifecycle updates (checkout completion / cancellation), causing billing state drift and delayed activation/downgrade. This directly affects conversion and retention workflows.

## Changes Implemented
1. `src/jiraflow/billing/webhooks.py`
   - Added defensive UUID parsing in `handle_subscription_deleted()`.
   - Added defensive UUID parsing in `handle_checkout_session_completed()`.
   - Invalid UUID metadata now logs warning and safely no-ops instead of raising.

2. `tests/billing/test_billing_integration.py`
   - Added `test_subscription_deleted_invalid_organization_id_is_noop`.
   - Added `test_checkout_completed_invalid_org_id_is_noop`.
   - Both verify DB isn't touched (`execute`/`commit` not called) on invalid UUID.

## Validation
Ran targeted tests:

```bash
uv run pytest -q tests/billing/test_billing_integration.py -k "invalid_organization_id_is_noop or checkout_completed_invalid_org_id_is_noop or subscription_deleted_by_subscription_id"
```

Result: **3 passed**.

## Commit
- Planned message: `fix(billing): guard webhook org UUID parsing to prevent Stripe event crashes`
