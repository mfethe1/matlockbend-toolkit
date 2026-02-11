# JiraFlow 15-Minute Sprint — 2026-02-10 23:30 EST

## Task Chosen
**Revenue-protection checkout hardening:** accept common annual billing aliases (`yearly`, `annually`, `year`) so valid customer checkout requests don’t fail with 422.

## Why this matters
If frontend, sales tooling, or API consumers send `yearly` instead of strict `annual`, checkout can fail before Stripe session creation. This is direct conversion loss risk.

## Changes shipped
1. Added billing interval alias normalization validator in:
   - `src/jiraflow/api/routes/billing.py`
2. Applied normalization to both request models:
   - `CreateCheckoutRequest`
   - `CreateSubscriptionRequest`
3. Added coverage in:
   - `tests/test_billing.py`
   - Parametrized test for `yearly`, `annually`, and `year`

## Test run
```bash
.venv/bin/pytest -q tests/test_billing.py
```
Result: **6 passed**

## Git
- Repo: `jira_agent_local`
- Commit: `d8680d6`
- Message: `billing: accept yearly billing interval aliases at checkout`

## Measurable impact
- Reduces 422 checkout failures caused by interval wording mismatch.
- Improves robustness of revenue path without changing Stripe/business logic.
