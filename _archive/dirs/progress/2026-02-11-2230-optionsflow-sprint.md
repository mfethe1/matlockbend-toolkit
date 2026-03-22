# 15-Minute Sprint — OptionsFlow (Trading Infrastructure)

## Objective
Harden opportunity deduping so malformed IV-rank payloads cannot poison ranking logic.

## Why this matters
Market data APIs can occasionally emit non-finite numeric strings (e.g., `"inf"`, `"nan"`). If untreated, these values can incorrectly dominate sort/ranking and produce low-quality trade candidates.

## Changes shipped
1. **Sanitized numeric normalization in `trading/main.py`**
   - Updated `_to_float(...)` to reject non-finite values via `math.isfinite(...)`.
   - Non-finite values now cleanly fall back to the provided default.

2. **Added regression coverage in `trading/tests/test_main_proposals.py`**
   - New test: `test_dedupe_ignores_non_finite_iv_rank_values`
   - Verifies that `"inf"` IV-rank no longer overrides valid finite IV-rank records for the same ticker.

## Validation
- Ran test suite in `trading/`:
  - **Result:** `81 passed`

## Git
- Commit: `7d1f95a`
- Message: `trading: harden IV rank parsing against non-finite API values`
