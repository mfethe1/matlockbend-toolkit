# 15-min sprint — FermWare Controller — 2026-02-10 03:30

## Goal
Harden simulator CLI so invalid `--organism` values fail fast instead of silently defaulting to CHO.

## Shipped
- Simulator CLI now validates `--organism` (accepts only `ecoli` or `cho`) and raises a clear `typer.BadParameter` for anything else.
- Added a regression test ensuring unknown organism is rejected.

## Files changed
- `projects/fermware-controller/src/fermware/simulator/cli.py`
- `projects/fermware-controller/tests/test_cli.py`

## Tests
- `pytest -q` (9 passed)

## Notes
This prevents quiet misconfiguration in demos/tests where a typo in `--organism` previously resulted in CHO kinetics without warning.
