# JiraFlow 15-minute sprint (2026-02-12 08:15 ET)

## Goal
Reduce billing checkout friction by accepting shorter billing interval aliases.

## Change shipped
- Added `billing_interval` aliases:
  - Monthly: `m`
  - Annual: `a`
- Updated tests to cover these aliases.

## Tests
- `pytest -q tests/test_billing.py::test_create_checkout_accepts_annual_aliases tests/test_billing.py::test_create_checkout_accepts_monthly_aliases`
  - Result: **PASS** (11/11)

## Commit
- `1de009c` — `billing: accept 'm'/'a' aliases for billing_interval`

## Notes / impact
- Small but user-facing: fewer 422s when integrating via CLI/scripts or quick API calls during sales/onboarding.
