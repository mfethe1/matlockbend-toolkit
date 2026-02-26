# 15-Minute Sprint — OptionsFlow (Trading Infrastructure)

**Time:** 2026-02-11 10:00 EST  
**Project:** OptionsFlow / trading risk engine  
**Focus:** Risk guardrail reliability across day boundaries

## What I shipped
Implemented **automatic daily P&L window rollover** in `trading/risk_manager.py` so the kill-switch correctly resets on a new trading day.

### Changes
- Added `_roll_daily_window_if_needed(as_of)` helper in `RiskManager`
- Updated `can_open_position()` to:
  - accept optional `as_of` timestamp for deterministic checks/tests
  - auto-reset `daily_pnl` when date changes
- Added unit tests in `trading/tests/test_risk_manager_state.py`:
  - `test_auto_resets_daily_pnl_on_new_day`
  - `test_does_not_reset_daily_pnl_same_day`

## Why this matters
Prevents stale prior-day losses from incorrectly locking out valid new-day trades, while preserving same-day kill-switch enforcement.

## Validation
Ran test suite:
- `python3 -m unittest discover -s trading/tests -p 'test_*.py'`
- Result: **11 tests passed**

## Commit
- Message: `trading: auto-reset daily kill-switch window with new-day tests`
