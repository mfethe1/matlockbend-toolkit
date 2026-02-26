# JiraFlow 15-min Sprint — 2026-02-12 06:45 ET

## Goal
Harden subscription gating against inconsistent Stripe/status casing.

## Shipped
- Normalized `OrganizationModel.subscription_status` to lowercase in `get_organization_subscription()` so gating checks are case-insensitive.
- Added test coverage to ensure casing is normalized (`"ACTIVE" -> "active"`).

## Why it matters
Prevents false paywall blocks when upstream systems (Stripe/webhooks/admin overrides) send unexpected casing for subscription status.

## Tests
- `pytest -q tests/billing/test_gating.py`

## Commit
- `27b2558` — Normalize subscription status casing in gating
