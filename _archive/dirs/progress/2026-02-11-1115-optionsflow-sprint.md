# 15-Minute Sprint — OptionsFlow

**Time:** 2026-02-11 11:15 EST  
**Focus:** UnusualWhales ingestion hardening + test coverage

## What I shipped

Implemented a reliability fix in `trading/unusual_whales.py` to prevent bad/variant API payloads from breaking flow analysis:

1. Added `_to_float()` numeric coercion helper
   - Handles `int`, `float`, numeric strings, comma-separated strings (`"75,000"`), and `None`
   - Falls back safely to `0.0` for malformed values

2. Hardened `analyze_flow_sentiment()`
   - Converts `volume`/`premium` to numeric safely before calculations
   - Coerces text fields (`option_type`, `sentiment`) defensively

3. Improved ticker extraction in `scan_high_activity()`
   - Added fallback chain: `ticker` → `ticker_symbol` → `symbol`
   - Normalizes to uppercase/trimmed ticker keys

## Tests added

Created `trading/tests/test_unusual_whales.py` with 2 new tests:
- `test_analyze_flow_sentiment_handles_string_numbers`
- `test_scan_high_activity_uses_ticker_symbol_fallback`

## Validation

Ran full trading unit suite:

```bash
python3 -m unittest discover -s trading/tests -p 'test_*.py' -v
```

**Result:** 18/18 tests passing.

## Impact

- Reduces runtime risk from API schema variance and mixed data types
- Improves signal-quality reliability for OptionsFlow confirmation scoring
- Adds guardrail tests to prevent regressions in flow ingestion
