# 15-Minute Sprint — OptionsFlow

**Time:** 2026-02-12 00:30 EST  
**Project:** OptionsFlow (`trading/`)

## Objective
Harden earnings-date handling so the scanner correctly blocks near-term earnings when upstream APIs provide Unix **milliseconds** timestamps (common payload format).

## Change Shipped
- Updated `trading/main.py` in `_parse_earnings_date`:
  - Added finite numeric validation for numeric earnings payloads.
  - Added auto-detection for Unix-millisecond timestamps (`>= 1_000_000_000_000`) and conversion to seconds.
- Added regression coverage in `trading/tests/test_main_proposals.py`:
  - `test_earnings_window_rejects_near_term_unix_milliseconds_timestamp`

## Why This Matters
Prevents false negatives in earnings proximity checks caused by ms/seconds mismatch, reducing the chance of opening premium-selling positions too close to earnings volatility events.

## Validation
```bash
trading/.venv/bin/python -m pytest trading/tests/test_main_proposals.py -q
```
Result: **38 passed**

## Commit
Planned commit message:
`fix(optionsflow): support unix-ms earnings timestamps in earnings window filter`
