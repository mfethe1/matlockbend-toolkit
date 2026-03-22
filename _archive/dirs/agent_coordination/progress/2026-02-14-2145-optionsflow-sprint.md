# 2026-02-14 21:45 — OptionsFlow / Trading — 15m Sprint

## Goal
Harden `trading/monitor_system.py` (runs every ~15m) so it’s reliable under cron:
- no overlapping runs
- consistent env loading
- tolerate alternate env var names

## Change Summary
- Added `utils.lock.file_lock` guard to prevent overlapping monitor runs.
- Added `utils.env.load_simple_env_files` to load:
  - `trading/.env`
  - `~/.openclaw/trading.env`
  (without overriding existing env)
- Added UW API key fallback env var names:
  - `UNUSUALWHALES_API_KEY`
  - `UNUSUAL_WHALES_KEY`
- Made shared status write create parent dirs if needed.

## Files
- `trading/monitor_system.py`

## Validation
- `python3 -m py_compile trading/monitor_system.py`

## Notes
This reduces flakiness + prevents duplicated refresh/check runs when the network/API is slow.
