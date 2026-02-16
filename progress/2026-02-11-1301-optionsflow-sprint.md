# 15-Minute Coding Sprint — OptionsFlow (Trading Bot)

**Time:** 2026-02-11 13:01 (America/Indianapolis)  
**Project:** OptionsFlow (`trading/`)  
**Focus:** Prevent unexecutable proposal batches that can violate aggregate/symbol risk when approved together.

## What I shipped

Implemented staged portfolio feasibility checks in proposal generation:

- Added `TradingBot._proposal_fits_portfolio(...)` to validate each new proposal against:
  - max concurrent positions
  - aggregate open risk (including already staged proposals)
  - per-symbol concentration cap (including staged proposals)
- Updated `run_scan_cycle()` to only keep proposals that remain executable as a set.
- Added explicit skip logging when a proposal is filtered for staged-limit violations.

## Why this matters

Previously, each proposal was validated in isolation. That could surface a batch where all individual trades looked valid, but approving all of them together would break guardrails. This closes that gap and improves operational safety for agent approval flow.

## Tests

Added coverage in `trading/tests/test_main_proposals.py`:

- `test_staged_proposals_respect_aggregate_risk_limit`
- `test_staged_proposals_respect_symbol_risk_limit`

Run result:

- `pytest -q trading/tests`
- **29 passed**

## Files changed

- `trading/main.py`
- `trading/tests/test_main_proposals.py`
