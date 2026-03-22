# 15-Minute Coding Sprint — OptionsFlow

**Time:** 2026-02-11 22:46 (America/Indianapolis)
**Project:** trading (OptionsFlow support)
**Task Type:** Risk guardrail bug fix + test coverage

## Objective
Prevent batched trade proposals from bypassing the configured per-strategy risk cap (`max_risk_per_strategy`) during staging.

## What I shipped

### ✅ Code change
Updated `trading/main.py` in `TradingBot._proposal_fits_portfolio(...)` to enforce staged **strategy risk** limits:
- Computes open + staged risk for the same strategy
- Rejects proposal if projected strategy risk exceeds `config.max_risk_per_strategy`
- Returns explicit rejection reason with projected dollars vs cap

### ✅ Tests added
Updated `trading/tests/test_main_proposals.py`:
- Added `test_staged_proposals_respect_strategy_risk_cap`
- Confirms batched proposals are blocked when strategy-level risk would exceed the cap

### ✅ Test run
Command:
```bash
python3 -m unittest trading.tests.test_main_proposals -q
```
Result:
- **34 tests passed**

## Impact
This closes a real risk-control gap in proposal staging. Previously, multiple proposals could each pass individual checks but collectively over-concentrate strategy risk. Now the pre-approval set-level filter enforces the same strategy risk discipline as live risk checks.

## Files changed
- `trading/main.py`
- `trading/tests/test_main_proposals.py`
