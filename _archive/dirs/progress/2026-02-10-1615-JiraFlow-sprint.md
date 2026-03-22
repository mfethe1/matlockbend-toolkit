# JiraFlow Sprint — 2026-02-10 16:15 (15 min)

## Goal
Prevent unbounded growth of the Stripe webhook idempotency table (`processed_webhook_events`) by adding opportunistic cleanup.

## Change Summary
- Added `cleanup_processed_webhook_events(session, max_age_days=30)` utility in `src/jiraflow/billing/webhook_events.py`.
- Wired probabilistic cleanup into Stripe webhook handler (`/api/v1/webhooks/stripe`): ~2% of webhook deliveries delete tracker rows older than 45 days and log deletion count.
  - Cleanup failures are swallowed (warn only) so webhooks never fail due to housekeeping.
- Added async test to verify cleanup deletes only old rows.

## Files Changed
- `src/jiraflow/billing/webhook_events.py`
- `src/jiraflow/api/routes/webhooks.py`
- `tests/billing/test_webhook_events.py`

## Tests
```bash
BILLING_STRIPE_PUBLISHABLE_KEY=pk_test_dummy .venv/bin/python -m pytest -q tests/billing/test_webhook_events.py
```

## Commit
- `92e3d94` — Add cleanup for Stripe webhook idempotency table

## Notes / Follow-ups
- Consider promoting `max_age_days` and cleanup probability to settings.
- Add an explicit scheduled maintenance task (daily) if we want deterministic cleanup rather than probabilistic.
