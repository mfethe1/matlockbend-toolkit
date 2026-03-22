# 15-Minute Coding Sprint — OptionsFlow

**Time:** 2026-02-11 23:00 EST  
**Project:** OptionsFlow (`trading/`)

## Task Chosen (High Impact)
Harden risk guardrails by normalizing `symbol` and `strategy` inputs to prevent whitespace/casing variants from bypassing concentration caps.

## What I Shipped
### Code changes
- Added normalization helpers in `trading/risk_manager.py`:
  - `_normalize_symbol()` → `strip().upper()`
  - `_normalize_strategy()` → `strip().lower()`
- Updated concentration checks in `can_open_position()` to use normalized values for both incoming params and existing open positions.
- Updated `get_status()` aggregation to use normalized symbol/strategy keys.
- Updated `add_position()` to:
  - reject empty/whitespace-only symbol or strategy
  - normalize and persist symbol/strategy on accepted positions

### Test coverage added
In `trading/tests/test_risk_manager_state.py`:
- `test_rejects_symbol_cap_with_whitespace_variants`
- `test_rejects_strategy_cap_with_whitespace_variants`
- `test_add_position_normalizes_symbol_and_strategy`

## Validation
- Ran test suite in `trading/`:
  - `pytest -q`
  - **Result:** `85 passed in 0.06s`

## Commit
- **Hash:** `d4d4853`
- **Message:** `trading: normalize symbol/strategy to enforce concentration caps`

## Impact
Prevents a realistic risk-policy bypass (e.g., `"  aapl  "` / `"  IRON_CONDOR  "`) that could have allowed excess concentration and hidden exposure in live trading telemetry.
