# 15-Minute Coding Sprint — OptionsFlow

**Time:** 2026-02-11 16:30 America/Indianapolis
**Project:** OptionsFlow (`trading/`)

## Task Chosen
Harden high-IV ticker deduplication against mixed-type API payloads (e.g., `iv_rank` returned as string), so scan cycles don’t fail or rank incorrectly.

## Implementation
- Updated `trading/main.py`:
  - Added `TradingBot._to_float(...)` helper for safe numeric coercion.
  - Updated `_dedupe_high_iv_stocks(...)` to compare normalized float IV ranks.
  - Canonicalized stored `iv_rank` to float in deduped payloads.

## Tests
- Added regression coverage in `trading/tests/test_main_proposals.py`:
  - `test_dedupe_handles_string_iv_rank_without_type_errors`
- Ran full suite:
  - `pytest -q` → **54 passed**

## Commit
- `0a429e5` — `trading: harden IV-rank dedupe for mixed-type API payloads`
