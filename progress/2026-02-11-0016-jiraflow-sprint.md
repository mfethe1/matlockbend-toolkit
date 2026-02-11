# 15-Minute Sprint — JiraFlow

**Time:** 2026-02-11 00:16 (America/Indianapolis)  
**Focus:** Billing reliability (revenue-critical webhook path)

## Task Chosen
Fix Stripe `checkout.session.completed` webhook parsing so organization metadata is reliably extracted for subscription activation.

## Why this matters
If metadata is missed, checkout succeeds in Stripe but JiraFlow may fail to map/activate the customer org internally. That creates failed activations and support/revenue friction.

## Changes Shipped
1. **Webhook parsing fix** in `src/jiraflow/billing/service.py`
   - For `checkout.session.completed`, now reads metadata from top-level `data["metadata"]` first.
   - Keeps backward-compatible fallback to old `subscription_data.metadata` path.

2. **Regression test added** in `tests/billing/test_service.py`
   - New test: `test_handle_checkout_session_completed_prefers_top_level_metadata`
   - Verifies top-level metadata is passed through correctly.

## Validation
Ran targeted tests:

```bash
pytest tests/billing/test_service.py -k "checkout_session_completed_prefers_top_level_metadata or invalid_signature"
```

Result: **2 passed**

## Commit
`1ce5abb` — `fix(billing): preserve checkout session metadata for org activation`

## Next quick follow-up (optional)
Add a route-level integration test covering full webhook route dispatch for `checkout.session.completed` to ensure org activation succeeds end-to-end.
