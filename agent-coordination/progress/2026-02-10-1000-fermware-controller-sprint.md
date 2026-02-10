# FermWare Controller — 15-minute sprint (2026-02-10 10:00 ET)

## Goal
Fix simulator runtime so it runs **at least** the user-requested duration (avoid truncation from `int()` step rounding).

## Change shipped
- Updated `sim run` step calculation to use `ceil()` (with `max(1, …)`) instead of `int()` truncation.
- Added `actual_duration_hours` to `--summary-json` output.
- Updated CLI output string to show actual vs requested duration.
- Updated/strengthened CLI test to assert `actual_duration_hours >= duration_hours`.

## Tests
- `make test` (pytest) ✅

## Commit
- `228d918` — `fermware-controller: simulate at least requested duration (ceil steps)`

## Files
- `projects/fermware-controller/src/fermware/simulator/cli.py`
- `projects/fermware-controller/tests/test_cli.py`
