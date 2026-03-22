# JiraFlow 15-Minute Sprint (Billing API conversion boost)

## Task Chosen
Added annual savings metadata to `/api/v1/billing/plans` so frontend pricing UI can show clear annual discount messaging without recomputing values client-side.

## Why this matters
Revenue-focused improvement: clearer pricing value props ("save X% annually") improves checkout conversion and reduces frontend logic drift.

## Changes shipped
- `PlanResponse` now includes:
  - `annual_savings_amount`
  - `annual_savings_percent`
- `/plans` route now computes savings deterministically from configured plan prices:
  - `annual_savings_amount = max(0, monthly*12 - annual)`
  - `annual_savings_percent = int((savings / (monthly*12)) * 100)` (0 when monthly is 0)
- Extended billing tests to validate:
  - new schema keys are present
  - savings values are correct for every returned plan

## Validation
Ran:
```bash
.venv/bin/pytest -q tests/test_billing.py
```
Result: **17 passed**

## Commit
`66a06dd` — `billing: expose annual savings metadata in plans API`
