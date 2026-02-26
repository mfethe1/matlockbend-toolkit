# 15-Minute Sprint — OptionsFlow (Trading Risk Config)

**Time:** 2026-02-11 17:45 EST
**Project:** OptionsFlow (`trading/`)
**Objective:** Prevent invalid risk config that could allow impossible per-symbol position caps.

## What I shipped
- Added a new config validation rule in `trading/config.py`:
  - `max_open_positions_per_symbol` must not exceed `max_concurrent_positions`.
- Added test coverage in `trading/tests/test_config_validation.py`:
  - `test_rejects_symbol_cap_above_max_concurrent_positions`

## Why this matters
- Prevents contradictory risk settings (e.g., 3 positions allowed per symbol while global max positions is 2).
- Hardens guardrails before execution phases and dashboard rollout.

## Verification
- Ran:
  - `trading/.venv/bin/python -m pytest trading/tests/test_config_validation.py -q`
- Result:
  - `12 passed in 0.01s`

## Commit
- `25d017f` — trading: enforce symbol cap <= max concurrent positions
