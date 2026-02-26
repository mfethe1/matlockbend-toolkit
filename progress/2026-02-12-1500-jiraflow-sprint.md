# JiraFlow — 15-minute sprint (2026-02-12 15:00 ET)

## Goal
Tighten test coverage around checkout redirect URL validation to prevent unsafe/invalid redirect targets.

## Changes shipped
- Added 2 new Pydantic model validation tests for `CreateCheckoutRequest`:
  - Reject URLs containing whitespace
  - Reject `http://` redirect targets outside localhost

## Why this matters
- Prevents redirect parser confusion / control-character edge cases
- Enforces HTTPS in prod flows, reducing downgrade risk

## Tests
- `uv run pytest -q tests/api/test_billing.py::TestBillingIntervalAliases`

## Commit
- `cea5bd8` — `test(billing): tighten checkout URL validation coverage`
