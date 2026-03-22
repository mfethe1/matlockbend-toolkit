# 15-Minute Sprint — OptionsFlow

## Task Chosen
Harden risk-state persistence so guardrails survive restarts regardless of launch directory.

## What I shipped
- Updated `trading/main.py` to use an absolute state path anchored to module location:
  - `self.state_file = <repo>/trading/risk_state.json`
- Bot now loads state on startup:
  - `self.risk_manager.load_state(self.state_file)`
- Bot now saves state using the same path in both normal loop and Ctrl+C shutdown paths.

## Why this matters
Prevents accidental reset/drift of risk controls when process is launched from a different working directory, reducing chance of opening positions with stale or missing risk context.

## Tests
- Added test: `test_trading_bot_loads_risk_state_from_module_directory`
- Full suite run:
  - `pytest -q` → **27 passed**

## Files changed
- `trading/main.py`
- `trading/tests/test_main_proposals.py`
