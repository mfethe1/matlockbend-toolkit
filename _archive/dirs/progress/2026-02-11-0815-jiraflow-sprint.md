# JiraFlow 15-Minute Sprint — 2026-02-11 08:15 EST

## Objective
Reduce checkout friction for paid conversions by accepting more real-world billing interval aliases in API requests.

## Change Shipped
Updated billing interval alias normalization in `CreateCheckoutRequest` path:
- Added monthly alias: `months`
- Added annual aliases: `years`, `ann`
- Existing aliases (`month`, `monthly`, `year`, `yearly`, `annual`, `annually`, etc.) remain supported

## Files Changed
- `src/jiraflow/api/routes/billing.py`
- `tests/test_billing.py`

## Test Coverage Added
Expanded alias tests for checkout endpoint:
- Annual aliases now include: `yearly`, `annually`, `year`, `years`, `ann`, ` yr `
- New monthly alias test includes: `month`, `months`, ` mo `

## Validation
Ran:
```bash
uv run pytest -q tests/test_billing.py -k "accepts_annual_aliases or accepts_monthly_aliases"
```
Result: **9 passed**

## Commit
`8ff707b` — `billing: accept common monthly/annual interval aliases in checkout`

## Impact
Small but direct conversion hardening: fewer 422-style validation mismatches from UI/client wording variations during Stripe checkout flow.
