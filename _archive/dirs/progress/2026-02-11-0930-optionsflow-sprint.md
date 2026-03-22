# 15-Min Coding Sprint — OptionsFlow

**Time:** 2026-02-11 09:30 EST  
**Project:** OptionsFlow (`trading/`)  
**Focus:** Risk guardrail hardening + test coverage

## What I shipped

Implemented two risk-safety improvements in `trading/risk_manager.py`:

1. **Input validation for risk amount** in `can_open_position`:
   - Rejects non-finite or non-positive values (`<= 0`, `NaN`, `inf`)
   - Prevents malformed orders from bypassing guardrail assumptions

2. **Duplicate position ID protection** in `add_position`:
   - Rejects any position with an already-used `position_id`
   - Prevents double-booking and state corruption in tracking/P&L

## Tests added

Updated `trading/tests/test_risk_manager_state.py` with:

- `test_rejects_non_positive_risk`
- `test_rejects_duplicate_position_id`

## Validation run

Executed:

```bash
python3 -m unittest trading.tests.test_risk_manager_state -v
```

Result: **5 tests passed**.

## Commit

Planned commit message:

`trading: harden risk manager input validation and block duplicate position ids`
