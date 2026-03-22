# 15-Minute Sprint — OptionsFlow

**Time:** 2026-02-11 22:01 (America/Indianapolis)
**Project:** OptionsFlow (`trading/`)
**Task:** Harden earnings-date guardrail parsing to accept additional upstream payload formats.

## What shipped
- Extended `_parse_earnings_date` in `trading/main.py` to support:
  - Python `date` objects
  - Unix timestamp (`int` / `float`) payloads
- Kept invalid timestamp handling safe (returns `None` on parse errors).
- Added tests in `trading/tests/test_main_proposals.py`:
  - accepts `date` payload when earnings are outside the risk window
  - rejects near-term unix timestamp earnings events

## Why this matters
Upstream feeds often mix date formats. This prevents false negatives in earnings-risk filtering and reduces chance of opening premium-selling trades too close to earnings.

## Validation
- `pytest -q trading/tests/test_main_proposals.py` → **32 passed**
- `pytest -q trading/tests` → **80 passed**
