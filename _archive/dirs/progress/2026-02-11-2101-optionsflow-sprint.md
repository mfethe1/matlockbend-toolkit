# 15-Minute Sprint — OptionsFlow/Trading

## Task
Harden quote and price validation in the trading orchestrator to prevent malformed market payloads (`nan`/`inf`) from passing risk and spread filters.

## Changes shipped
- Updated `trading/main.py`:
  - Added `math.isfinite` check in `_extract_last_price` to reject non-finite values.
  - Added non-finite guard in `_extract_bid_ask` so invalid bid/ask values are rejected before spread math.
- Added tests in `trading/tests/test_main_proposals.py`:
  - `test_option_spread_ratio_rejects_non_finite_quotes`
  - `test_scan_for_opportunities_rejects_non_finite_last_price`

## Validation
- `pytest -q trading/tests/test_main_proposals.py` → **30 passed**
- `pytest -q` (from `trading/`) → **75 passed**

## Impact
Prevents invalid upstream payloads from creating false-positive opportunities or letting spread checks pass with corrupted quote math.
