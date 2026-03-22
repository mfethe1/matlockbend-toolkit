# 2026-02-12 14:30 JiraFlow – 15-min sprint

## Goal
Add coverage for an edge-case in billing plan overrides where `bool` values (which are subclasses of `int`) could accidentally be accepted as numeric overrides.

## Changes
- Added test: `test_apply_plan_overrides_ignores_bool_numeric_fields`
  - Verifies `starter_price_monthly=True`, `starter_tickets_per_month=False`, etc. do **not** mutate the global `PLANS` table.

## Test
- `uv run pytest -q tests/billing/test_plan_overrides.py`

## Commit
- `e3bb749` — `test(billing): ensure plan overrides ignore bool values`
