# OptionsFlow 15-minute sprint (2026-02-11 18:01 EST)

## Task chosen
Fix a portfolio-risk gap where staged proposals could bypass the per-strategy cap before execution.

## What shipped
- `trading/main.py`
  - `propose_trade()` now passes both `symbol` and `strategy` into `risk_manager.can_open_position(...)`.
  - `_proposal_fits_portfolio()` now enforces `max_open_positions_per_strategy` across **open + staged + candidate** proposals.

## Why this matters
Prevents over-concentration in a single strategy during batch proposal generation (a real guardrail for live paper-trading/execution).

## Test run
- `trading/.venv/bin/python -m pytest trading/tests -q`
- Result: **64 passed**

## Commit
- `ef4b564` — `trading: enforce staged strategy caps in proposal pipeline`
