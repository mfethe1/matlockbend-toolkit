# 15-Minute Coding Sprint — OptionsFlow

**Time:** 2026-02-11 13:16 EST  
**Project:** OptionsFlow (`trading/`)  
**Objective:** Improve trade quality by filtering low-premium setups before risk checks.

## What I shipped

Implemented a **minimum premium-to-risk filter** for trade proposals:

- Added `min_credit_to_risk_ratio` config (default `0.30`) in `trading/config.py`
- Added validation to reject invalid ratio values (`<= 0` or `> 1`)
- Updated `TradingBot.propose_trade()` in `trading/main.py` to:
  - Compute premium/risk ratio
  - Reject proposals below threshold before risk-manager checks
  - Include `premium_to_risk_ratio` in proposal payload for visibility/logging

## Why this matters

This blocks weak reward/risk setups early and improves expected trade quality without increasing portfolio risk.

## Tests run

- `pytest -q trading/tests/test_main_proposals.py trading/tests/test_config_validation.py` → **14 passed**
- `pytest -q trading/tests` → **32 passed**

## Files changed

- `trading/config.py`
- `trading/main.py`
- `trading/tests/test_config_validation.py`
- `trading/tests/test_main_proposals.py`

## Commit

- `7e31f45` — `feat(optionsflow): enforce minimum premium-to-risk ratio for proposals`
