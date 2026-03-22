# 15-Minute Coding Sprint — OptionsFlow

- **Timestamp:** 2026-02-11 12:16 (America/Indianapolis)
- **Project:** OptionsFlow (`trading/`)
- **Focus:** Risk guardrail hardening for safer live deployment

## Shipped Improvement
Implemented a **per-symbol concentration cap** in risk management to prevent overexposure to a single ticker.

### Why this is high-impact
- Reduces blow-up risk from stacking multiple positions on one symbol.
- Improves institutional-style risk controls before broker execution phase.
- Creates better telemetry for an oversight dashboard.

## Concrete Changes
1. Added `max_risk_per_symbol` config field (default `$7,000`) in `trading/config.py`.
2. Added validation rules:
   - per-symbol cap cannot be below per-position max risk
   - per-symbol cap cannot exceed aggregate open risk
3. Updated `RiskManager.can_open_position(...)` to enforce concentration cap when symbol is provided.
4. Updated `add_position(...)` to pass symbol into pre-trade risk check.
5. Enhanced `get_status()` output with:
   - `max_risk_per_symbol`
   - `symbol_risk` dictionary aggregated by ticker
6. Added test coverage:
   - config validation for invalid per-symbol cap values
   - concentration rejection when cap is exceeded
   - status reporting for per-symbol exposure
7. Updated `trading/README.md` risk guardrail docs.

## Test Run
```bash
pytest -q trading/tests
```
Result: **24 passed**

## Commit
- **Hash:** `2cc83b99372386bf65dcfc3a0b5e7f25505d6110`
- **Message:** `feat(trading): enforce per-symbol risk concentration cap`
