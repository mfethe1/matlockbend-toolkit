# JiraFlow 15-min Sprint — 2026-02-13 11:15 (ET)

## Goal
Hardening: prevent Stripe webhook handlers from crashing when `organization_id` metadata is malformed (non-UUID), while still allowing cancellation via `subscription_id` fallback.

## Shipped
- Added `_safe_uuid()` helper in `src/jiraflow/billing/webhooks.py`.
- Updated webhook handlers:
  - `handle_checkout_session_completed`: now safely parses org UUID; invalid values no longer raise.
  - `handle_subscription_deleted`: invalid `organization_id` now falls back to lookup by `subscription_id` (so cancellations still apply).
  - Refactored `handle_subscription_created` to use the helper for consistency.

## Tests
- Added `tests/billing/test_webhooks_uuid_safety.py` covering:
  - Invalid `organization_id` does not raise and does not update org.
  - Invalid `organization_id` in delete path still deactivates subscription via fallback.

Ran:
- `uv run -m pytest -q tests/billing/test_webhooks_uuid_safety.py`

## Commit
- `70b86fa` — "Harden billing webhook UUID parsing"
