# 15-Minute Coding Sprint — OptionsFlow

**Time:** 2026-02-11 16:15 EST  
**Project:** OptionsFlow (`trading/`)  
**Focus:** Improve proposal throughput by supporting additional quote payload formats in option spread checks.

## What I shipped

### ✅ Improvement implemented
Updated `TradingBot._extract_bid_ask()` in `trading/main.py` to normalize **more bid/ask key variants** from snapshot payloads:
- Existing: `bid` / `ask`, `p` / `P`
- Added: `bp` / `ap`, `b` / `a`

This prevents valid contracts from being incorrectly rejected as `Missing/invalid ... bid-ask quote` when providers return alternative quote field names.

### ✅ Test coverage added
Added `test_option_spread_ratio_supports_alt_bid_ask_keys` in:
- `trading/tests/test_main_proposals.py`

Confirms spread ratio works with `{ "bp": 1.0, "ap": 1.2 }` payloads.

## Validation

Ran full test suite in `trading/`:
- `pytest -q`
- Result: **53 passed**

## Commit

- **Commit:** `ff9a58d`
- **Message:** `trading: accept alternate bid/ask quote keys for spread filter`

## Impact

- Reduces false-negative trade rejections caused by quote schema variance.
- Increases robustness of liquidity/spread filters for live market data feeds.
