# 15-Minute Sprint — OptionsFlow (2026-02-11 14:15 EST)

## Task Chosen
Harden risk state restoration so one malformed position in persisted JSON does not wipe the full state.

## Why This Matters
State recovery reliability is critical for live trading infra. A partial corruption should degrade gracefully, not force full reset.

## Changes Shipped
- Updated `trading/risk_manager.py`:
  - Added `_as_finite_float(...)` validator for numeric persistence fields.
  - `load_state(...)` now validates `daily_pnl` as finite.
  - `load_state(...)` now restores positions entry-by-entry and **skips malformed records** instead of failing entire load.
  - Added warnings with index context for skipped records.

- Added tests in `trading/tests/test_risk_manager_state.py`:
  - `test_load_state_skips_malformed_positions_and_restores_valid_entries`
  - `test_load_state_non_finite_daily_pnl_starts_fresh`

## Validation
- Ran test suite:
  - `pytest -q`
  - Result: **42 passed**

## Commit
- Commit message: `trading: harden risk state loading and skip malformed positions`
