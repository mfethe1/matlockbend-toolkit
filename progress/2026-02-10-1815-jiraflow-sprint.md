# JiraFlow 15-min sprint — 2026-02-10 18:15 ET

## Goal
Unblock billing/Stripe config in deploys by accepting legacy `STRIPE_*` env var names (in addition to the newer `BILLING_*` names).

## Change shipped
- Updated `BillingSettings` to accept both `BILLING_*` and legacy `STRIPE_*` env vars via `validation_alias=AliasChoices(...)`.
- Includes Stripe keys + all plan price-id env vars.

## Files
- `src/jiraflow/core/config.py`

## Notes
- This is a deploy-hardening change: prevents “billing enabled but missing required settings” when the platform is configured with `STRIPE_*` env var names (per older docs/comments).

## Commands
- `python3 -m compileall -q src/jiraflow/core/config.py`

## Git
- Commit: `config: accept legacy STRIPE_* env vars for billing`
- Pushed to `main`
