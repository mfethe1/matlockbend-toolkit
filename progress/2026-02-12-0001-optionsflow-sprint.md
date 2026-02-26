# 15-Minute Sprint — OptionsFlow

**Time:** 2026-02-12 00:01 (America/Indianapolis)
**Project:** OptionsFlow (`trading/`)
**Focus:** Improve trade approval quality with projected risk telemetry

## What I shipped

Added projected post-trade guardrail metrics directly into each trade proposal in `trading/main.py`.

### Changes
- Added `TradingBot._projected_guardrail_snapshot()` to compute:
  - projected open positions
  - projected aggregate risk + utilization %
  - projected symbol risk + utilization %
  - projected strategy risk + utilization %
- Included this data under `proposal['projected_risk']` in `propose_trade()`.

## Why this matters
- Makes approvals faster and safer: approver can see immediate portfolio impact per trade.
- Reduces manual mental math before approving positions.
- Improves operator confidence and oversight for live trading flow.

## Test coverage
Updated `trading/tests/test_main_proposals.py`:
- Validates projected aggregate metrics are included and correctly computed.
- Validates projected symbol/strategy utilization reflects existing risk usage.

## Validation run
- `pytest -q` in `trading/`
- Result: **90 passed**

## Commit
- Planned commit message: `feat(trading): add projected risk telemetry to trade proposals`
