# JiraFlow 15-Minute Sprint (2026-02-11 08:01 EST)

## Task Chosen
Harden Stripe checkout webhook activation path to avoid data regression when `checkout.session.completed` arrives with a blank `customer_id`.

## Why This Matters
Revenue safety: a blank customer id from a retry/edge webhook should not erase an already-linked Stripe customer on the organization record. Preserving linkage reduces billing/support failures in paid activation flows.

## Changes Shipped
- **Code:** `src/jiraflow/billing/webhooks.py`
  - In `handle_checkout_session_completed`, only update `org.stripe_customer_id` when `customer_id` is truthy.
  - Prevents accidental overwrite to empty value.
- **Tests:** `tests/billing/test_billing_integration.py`
  - Added `test_checkout_completed_blank_customer_id_does_not_overwrite_existing_customer`.
  - Confirms existing customer linkage remains intact while subscription is activated.

## Test Run
```bash
uv run pytest -q tests/billing/test_billing_integration.py -k "checkout_completed_blank_customer_id or checkout_completed_falls_back_to_customer_email_lookup or checkout_completed_activates_subscription"
```

Result: **3 passed** (37 deselected)

## Commit
- **Hash:** `2928df7`
- **Message:** `fix(billing): preserve existing customer id on blank checkout webhook`
