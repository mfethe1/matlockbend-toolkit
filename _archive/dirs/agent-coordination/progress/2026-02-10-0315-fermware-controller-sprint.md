# FermWare Controller — 15-min sprint (2026-02-10 03:15 AM ET)

## Goal
Quick, shippable code-quality win in FermWare controller simulator.

## Change shipped
- Fixed Ruff lint failures in `BioreactorSimulator` by removing unused imports and an unused controller state variable.
  - Removed unused `dataclasses.field` import
  - Removed unused `math` import
  - Removed unused `_ph_integral` attribute

## Commands / verification
- `ruff check src tests`
- `pytest -q`

## Result
- Ruff: **All checks passed**
- Tests: **8 passed**

## Commit
- `21609db` — "FermWare controller: fix ruff unused imports in bioreactor simulator"
