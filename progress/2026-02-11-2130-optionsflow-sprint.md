# 15-Minute Coding Sprint — OptionsFlow

**Timestamp:** 2026-02-11 21:30 America/Indianapolis  
**Project:** OptionsFlow (`trading/`)  
**Sprint Goal:** Tighten strategy concentration guardrails to reduce correlated downside risk.

## What shipped

Implemented a new **max strategy risk cap** guardrail:

- Added `max_risk_per_strategy` to `TradingConfig` (default: `$9,000`)
- Added config validation:
  - Rejects per-strategy cap below `max_risk_per_position`
  - Rejects per-strategy cap above `aggregate_open_risk`
- Enforced strategy risk concentration in `RiskManager.can_open_position(...)`
  - Blocks new positions when strategy aggregate risk would exceed cap
- Expanded telemetry from `RiskManager.get_status()`:
  - `max_risk_per_strategy`
  - `strategy_risk`
  - `strategy_risk_utilization_pct`
- Added strategy risk alerting:
  - `STRATEGY_RISK_HIGH` at >=90% utilization

## Tests

Ran full test suite in `trading/`:

- **78 passed** (`pytest -q`)

Added coverage for:
- Config validation failures for per-strategy risk cap bounds
- Rejection when strategy risk concentration exceeds limit
- Status payload includes strategy risk and utilization metrics

## Business impact

This reduces hidden correlated exposure across same-strategy books (e.g., stacking too many iron condors), improving capital survivability and trustworthiness of autonomous trade proposals.

