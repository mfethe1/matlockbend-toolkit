# 15-Minute Sprint — OptionsFlow (Trading Risk Telemetry)

**Timestamp:** 2026-02-11 23:31 EST  
**Project:** OptionsFlow / trading  
**Task Type:** Risk management telemetry + alerting hardening

## What I shipped
Implemented symbol position-cap utilization telemetry in `RiskManager.get_status()` and added near-cap alerting.

### Code changes
- Added `symbol_position_utilization_pct` metric to status payload.
- Added new guardrail alert:
  - `SYMBOL_POSITION_CAP_HIGH` when a symbol reaches >=90% of symbol position count cap.
- Exposed the new metric in returned status dict for dashboard/automation consumers.

### Tests added/updated
Updated `trading/tests/test_risk_manager_state.py` to validate:
- Correct `symbol_position_utilization_pct` values per symbol.
- New `SYMBOL_POSITION_CAP_HIGH` alert appears in guardrail alert set when threshold is reached.

## Validation
Ran:
```bash
trading/.venv/bin/python -m pytest trading/tests/test_risk_manager_state.py -q
```
Result:
- **33 passed**

## Impact
- Better concentration risk visibility before hard rejects.
- Improves Phase 3 dashboard readiness (status payload now includes symbol position saturation telemetry).
- Enables proactive alerting when a ticker is close to symbolic position cap.
