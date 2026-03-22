# OptionsFlow 15-Min Sprint - 2026-02-11 13:45 EST

## Task Chosen
Deduplicate duplicated tickers from Massive high-IV scan before whale sentiment analysis.

## Why This Matters
Upstream market data can return duplicate ticker rows (case variants or multiple snapshots), which can:
- waste API calls,
- overweight a single symbol,
- generate duplicate proposals.

This directly improves scan quality and execution safety for the trading pipeline.

## Shipped
- Added `TradingBot._dedupe_high_iv_stocks()` in `trading/main.py`
  - canonicalizes ticker symbols to uppercase,
  - keeps the highest `iv_rank` row per ticker.
- `scan_for_opportunities()` now uses deduped unique tickers and reports both raw + unique counts.

## Tests
- Added tests in `trading/tests/test_main_proposals.py`:
  - `test_scan_for_opportunities_dedupes_duplicate_tickers`
  - `test_dedupe_prefers_highest_iv_rank_per_ticker`
- Test run:
  - `pytest -q trading/tests`
  - Result: **38 passed**

## Commit
- Prepared and committed to workspace git with message:
  - `trading: dedupe high-IV ticker inputs before opportunity scan`
