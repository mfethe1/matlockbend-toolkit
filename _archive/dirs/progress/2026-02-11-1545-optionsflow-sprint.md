# 15-Minute Sprint — OptionsFlow (2026-02-11 15:45 EST)

## Objective
Prevent staged trade proposals from bypassing per-symbol position-count caps during a single scan cycle.

## Why this matters
`propose_trade()` validates each trade individually, but `run_scan_cycle()` stages multiple proposals before execution. Without a staged symbol-count check, the bot could propose too many positions on one ticker in the same batch.

## Changes shipped
1. **Added staged per-symbol position cap enforcement** in `trading/main.py`:
   - Updated `_proposal_fits_portfolio(...)` to:
     - Count existing OPEN positions for symbol
     - Count staged proposals for symbol
     - Reject if projected symbol count exceeds `max_open_positions_per_symbol`
   - Kept existing staged symbol-risk and aggregate checks.

2. **Added regression test coverage** in `trading/tests/test_main_proposals.py`:
   - New test: `test_staged_proposals_respect_symbol_position_cap`
   - Verifies a third same-symbol staged proposal is rejected when cap is 2.

## Validation
- Ran test suite in `trading/`:
  - `pytest -q`
  - **Result:** `50 passed`

## Files touched
- `trading/main.py`
- `trading/tests/test_main_proposals.py`

## Commit
- Planned commit message: `trading: enforce staged per-symbol position cap in proposal batching`
