# JiraFlow 15-min Sprint — 2026-02-13 06:46 (America/Indianapolis)

## Goal
Harden Stripe webhook processing against concurrency/idempotency races so duplicate deliveries don’t cause 500s (which trigger retries and can delay billing state updates).

## Change
- `backend/app/api/stripe_routes.py`
  - Catch `sqlalchemy.exc.IntegrityError` on `ProcessedWebhookEventModel` insert/flush.
  - Treat it as an idempotent replay: rollback and return `{idempotent_replay: true}`.
  - Standardize `processed_at` to timezone-aware `datetime.now(UTC)`.

## Tests
- `python3 -m compileall -q backend/app/api/stripe_routes.py` (PASS)
- Pytest not run: system `pytest` missing `pytest_asyncio` in this environment.

## Commit
- `6ad4af4` — Fix Stripe webhook idempotency race (handle IntegrityError)

## Impact
Prevents rare but costly webhook race condition where two workers process the same Stripe `event_id` and one crashes on unique constraint, causing Stripe to retry and potentially delay subscription/billing updates.
