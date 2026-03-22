# OptionsFlow 15-Minute Sprint (2026-02-11 10:31 EST)

## Objective
Harden trading risk controls by preventing invalid P&L values from corrupting daily risk state.

## Shipped
- Added finite-number validation in `RiskManager.close_position()`.
- `close_position()` now rejects non-finite P&L inputs (`NaN`, `+/-inf`) and leaves position + daily P&L unchanged.
- Added regression test: `test_close_position_rejects_non_finite_pnl`.

## Files Changed
- `trading/risk_manager.py`
- `trading/tests/test_risk_manager_state.py`

## Validation
Executed:
- `python3 -m unittest trading.tests.test_risk_manager_state -v`

Result:
- ✅ 10/10 tests passing.

## Impact
- Protects risk ledger integrity during edge-case data ingestion failures.
- Prevents silent contamination of kill-switch logic from invalid numeric inputs.
