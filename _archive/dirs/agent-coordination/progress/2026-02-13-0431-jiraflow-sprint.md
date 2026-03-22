# JiraFlow 15-minute sprint — 2026-02-13 04:31 (America/Indianapolis)

## Goal
Fix Stripe `checkout.session.completed` webhook parsing so we reliably capture `organization_id` / metadata used for provisioning.

## What shipped
- **Bug fix:** `BillingService.handle_webhook()` now merges metadata from:
  - `data.metadata` (session-level) and
  - `data.subscription_data.metadata` (Checkout-created subscription)
- Adds `organization_id` to the webhook result when present in merged metadata.

## Tests
- Added unit test:
  - `test_handle_checkout_session_completed_merges_metadata`
- Ran:
  - `uv run pytest -q tests/billing/test_service.py::TestWebhookHandling::test_handle_checkout_session_completed_merges_metadata`

## Commit
- `4c48aa1` — Fix Stripe checkout.session.completed metadata handling

## Why this matters
Stripe Checkout often stores the critical provisioning identifiers (e.g., `organization_id`) in **session metadata**. Without this, post-checkout provisioning can silently fail or require manual intervention → directly impacts conversion/revenue.
