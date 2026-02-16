# 15-Min Sprint — OptionsFlow (Trading)

**Time:** 2026-02-11 16:45 America/Indianapolis
**Project:** OptionsFlow (`trading/`)
**Objective:** Improve execution safety by preventing false option spread quality passes.

## What I shipped
- Hardened `TradingBot._extract_bid_ask()` in `trading/main.py`.
- Removed fallback parsing from generic price keys (`p`/`P`) when evaluating option spread width.
- Kept only true bid/ask key families (`bid`/`ask`, `bp`/`ap`, `b`/`a`).
- Added explicit code comment documenting why generic price keys are unsafe for spread calculations.

## Why this matters
Using generic trade price fields as bid/ask can understate or misrepresent spread width, which could allow illiquid contracts through the risk filter. This patch makes proposal gating stricter and more reliable.

## Test coverage added
- Added `test_option_spread_ratio_rejects_generic_price_keys` in `trading/tests/test_main_proposals.py`.
- Verifies that quotes with only `p`/`P` are rejected (`None` spread ratio).

## Validation
- Ran test suite: `pytest -q`
- Result: **55 passed**

## Commit
- `de2388a` — `trading: tighten option spread quote parsing`
