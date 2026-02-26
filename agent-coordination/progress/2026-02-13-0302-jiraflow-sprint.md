# JiraFlow 15-min Sprint (2026-02-13 03:02)

## Goal
Add replay protection for Stripe webhooks to prevent duplicate billing side-effects during Stripe retries.

## Shipped
- Added Stripe webhook deduplication keyed by `event_id` with a **7-day TTL** (`webhook:stripe:event:<event_id>`).
- Returns `{status: "duplicate", event_id: ...}` early when a duplicate is detected.
- Added a security regression test asserting duplicate Stripe events are rejected (via cache hit).

## Files Changed
- `src/jiraflow/api/routes/webhooks.py`
- `tests/api/test_webhook_security.py`

## Tests
- Could not run pytest locally because `pytest-asyncio` dev dependency is missing in this environment:
  - conftest exits with: `Missing test dependency pytest-asyncio`.
  - Suggest: `uv sync --group dev` or `make sync` then run `pytest`.
- Ran `python3 -m compileall` on the modified route file (syntax check).

## Commit
- `Add Stripe webhook event_id deduplication` (12d725c)
