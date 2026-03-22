# 15-Minute Sprint — OptionsFlow

**Time:** 2026-02-11 13:30 EST  
**Project:** OptionsFlow (`trading/`)

## Task Chosen
Fix OCC option ticker construction in `MassiveClient` to prevent incorrect strike encoding from float precision truncation and add guardrails for invalid option types.

## Why This Matters
Incorrect option tickers can fetch wrong/empty snapshots and lead to bad strike selection decisions in automated strategy logic.

## Shipped Changes
1. Added `MassiveClient._build_option_ticker(...)` helper.
2. Fixed strike encoding from `int(strike * 1000)` to `int(round(strike * 1000))`.
3. Added explicit validation for `option_type` (`call`/`put` only).
4. Updated `get_options_snapshot(...)` to use the helper and safely return `None` on invalid input.
5. Added focused tests in `trading/tests/test_massive_client.py`:
   - Rounding precision edge case (`100.1`) to verify correct OCC ticker
   - Invalid option type rejection
   - Snapshot URL correctness
   - Invalid option type short-circuit (no API call)

## Test Result
```bash
source trading/.venv/bin/activate && pytest trading/tests -q
36 passed in 0.25s
```

## Commit
Planned commit message:
`fix(trading): harden Massive OCC ticker formatting and validate option types`
