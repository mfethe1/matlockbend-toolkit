# 15-Minute Sprint — OptionsFlow

## Objective
Harden opportunity scanning against malformed upstream market payloads that can crash the scan loop and block trade generation.

## Shipped
- Added `TradingBot._extract_last_price()` in `trading/main.py` to normalize/validate `last_price`.
- Updated `scan_for_opportunities()` to skip malformed rows with explicit reason logging instead of raising errors.
- Normalized accepted `last_price` values to float in opportunity payloads.

## Tests Added
- `test_scan_for_opportunities_skips_missing_last_price`
- `test_scan_for_opportunities_accepts_numeric_string_last_price`

## Test Run
- `trading/.venv/bin/python -m pytest trading/tests/test_main_proposals.py -q` → **21 passed**
- `trading/.venv/bin/python -m pytest trading/tests -q` → **62 passed**

## Commit
- `git commit -m "trading: skip malformed last_price rows during opportunity scan"`

## Impact
Prevents scanner crashes from partial/dirty market snapshots, improving bot uptime and preserving candidate flow for downstream proposal generation.
