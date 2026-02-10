# 15-min Sprint — FermWare demo (fermware-demo)

**When:** 2026-02-10 04:46 ET

## Goal
Fix a correctness issue in the fermentation simulator so displayed respiratory metrics (OUR/CER/RQ) are in the right units.

## Change shipped
- **Fixed OUR calculation**: `oxygenConsumption` is already in **mmol/L/h** (qO2Max mmol/g/h × biomass g/L × mu fraction). Removed erroneous extra conversion factor.
- Added unit sanity checks in tests ensuring OUR is on the expected mmol/L/h scale and deterministic RQ behavior.

## Tests
- `npm test` (vitest) — pass

## Commit
- `8a035b5` — *Fix OUR/CER units in fermentation simulator*
