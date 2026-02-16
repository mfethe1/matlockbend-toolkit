# 15-Minute Coding Sprint — OptionsFlow

## Task Chosen
Improve **trade sizing near portfolio limits** so the bot can still propose smaller valid trades instead of failing at full-size risk.

## Why This Matters
Previously, position sizing always targeted `max_risk_per_position` and relied on downstream risk checks to reject over-limit trades. That blocks otherwise valid smaller trades when aggregate/symbol/strategy capacity is partially used.

This update makes proposals more executable and should increase fillable opportunities under tight risk caps.

## Changes Shipped
### 1) Dynamic risk-budget sizing in `trading/main.py`
- Added `_available_risk_budget(ticker, strategy)` to compute remaining budget from:
  - per-position cap
  - aggregate remaining risk
  - symbol remaining risk
  - strategy remaining risk
- Updated `calculate_position_sizing()` to:
  - size contracts from remaining budget (not only max position risk)
  - return zero sizing if remaining budget is below `min_risk_per_position`

### 2) Test coverage in `trading/tests/test_main_proposals.py`
- Extended `_StubRiskManager` with `get_status()` support for sizing budget tests.
- Added test: `test_calculate_position_sizing_respects_remaining_aggregate_risk_budget`
- Added test: `test_calculate_position_sizing_returns_zero_when_budget_below_min_risk`

## Validation
Executed:
```bash
python3 -m unittest trading.tests.test_main_proposals trading.tests.test_risk_manager_state
```
Result: **69 tests passed**.

## Commit
`trading: size positions from remaining risk budget for executable proposals`
