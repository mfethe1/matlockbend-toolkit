# 15-min sprint — FermWare — 2026-02-10 00:30 (ET)

## Goal
Ship a concrete, testable quality improvement that supports FermWare credibility + maintainability.

## Change shipped
Added unit tests for the fermentation kinetics simulator (MonodKinetics / EColi / CHO) to lock in expected behavior:
- Growth rate returns 0 when substrate or O2 is 0
- Growth rate stays within (0, mu_max] at reasonable conditions
- Environmental inhibition (pH/temp outside optimal range) reduces growth rate
- Uptake/evolution rates return 0 when biomass <= 0
- OUR/CER scale linearly with activity (growth_rate / mu_max)

## Files
- `projects/fermware-controller/tests/test_kinetics.py`
- `.gitignore` (added `.venv/` etc. to avoid committing local venv)

## Test run
Created local venv and ran:
- `PYTHONPATH=src pytest -q` → **4 passed**

## Commit
- `Add unit tests for FermWare kinetics simulator` (workspace git commit `2869f70`)

## Next 15-min idea
Add a tiny CI-ish script (or Makefile target) to run `ruff` + `pytest` for fermware-controller with a single command, and document it in `ARCHITECTURE.md`.
