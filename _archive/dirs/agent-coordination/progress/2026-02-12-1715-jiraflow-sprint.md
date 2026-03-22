# JiraFlow — 15-minute sprint (2026-02-12 17:15 ET)

## Goal
Quick reliability/observability win: make Stripe route inclusion failures debuggable (avoid silent failures in certain deploy/env layouts).

## Shipped
- Improved FastAPI app startup logging when optional `backend.app.api.stripe_routes` cannot be imported:
  - capture exception and log `error=<msg>` instead of a bare warning
- Normalized OpenAPI tag for Stripe routes to `Billing` (consistent with the rest of the API docs)
- Removed a stray unreachable comment in the global exception handler

## Files changed
- `src/jiraflow/api/app.py`

## Tests
- `uv run pytest -q tests/api/test_health.py tests/api/test_request_id.py`

## Commit
- `e9269f5` — Log stripe router import failures and normalize tag
