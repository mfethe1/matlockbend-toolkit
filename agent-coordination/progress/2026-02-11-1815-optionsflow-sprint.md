# 15-Minute Sprint — OptionsFlow (2026-02-11 18:15 EST)

## Task Chosen
Implemented **earnings-window risk filter** to avoid opening new premium-selling trades too close to earnings announcements.

## Why this matters
- Earnings events can cause gap risk and volatility shocks that break spread assumptions.
- This reduces avoidable drawdowns and improves proposal quality for automated scans.

## What shipped
1. Added config guardrail:
   - `min_days_before_earnings` (default: 7)
2. Added earnings-date parsing and validation in `trading/main.py`:
   - Supports `YYYY-MM-DD` and ISO8601 strings.
   - Rejects malformed earnings payloads.
3. Added pre-trade scan filter:
   - Skips symbols with earnings inside configured buffer.
4. Added test coverage in `trading/tests/test_main_proposals.py`:
   - Skips near-term earnings
   - Accepts far-enough earnings
   - Rejects invalid earnings payload

## Validation
- Test suite run: `pytest -q`
- Result: **67 passed**

## Commit
- Pending in this sprint step (committed immediately after this note).
