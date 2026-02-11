# 2026-02-10 20:30 ET — JiraFlow 15-min sprint

## Goal (revenue-critical)
Fail fast on misconfigured Stripe billing env so checkout/webhooks don’t silently half-work.

## Change
**Stricter BillingSettings validation** when any billing/Stripe value is present:
- still requires core Stripe keys:
  - `BILLING_STRIPE_SECRET_KEY`
  - `BILLING_STRIPE_PUBLISHABLE_KEY`
  - `BILLING_STRIPE_WEBHOOK_SECRET`
- now also requires Stripe **Price IDs for paid plans**:
  - `BILLING_STRIPE_PRICE_STARTER_MONTHLY`
  - `BILLING_STRIPE_PRICE_STARTER_ANNUAL`
  - `BILLING_STRIPE_PRICE_PRO_MONTHLY`
  - `BILLING_STRIPE_PRICE_PRO_ANNUAL`
  - `BILLING_STRIPE_PRICE_TEAM_MONTHLY`
  - `BILLING_STRIPE_PRICE_TEAM_ANNUAL`
- free plan monthly price ID remains optional.

Files:
- `src/jiraflow/core/config.py`

## Tests
Added unit tests with env isolation (conftest sets env via global Settings instance):
- `tests/core/test_billing_settings_validation.py`

Ran:
```bash
../.uv-venvs/jira_agent/bin/python -m pytest -q tests/core/test_billing_settings_validation.py
```

## Result
Prevents “billing partially enabled” states that break checkout creation due to missing price IDs.

## Git
Commit: `7ecdad0` — `billing: validate Stripe price IDs when billing enabled`
