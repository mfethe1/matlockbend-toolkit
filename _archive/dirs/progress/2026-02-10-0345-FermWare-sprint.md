# 15-min Sprint — FermWare Controller — 2026-02-10 03:45 ET

## Goal
Expose the fermentation simulator under the main `fermware` CLI so users can run demos with a single entrypoint.

## Shipped
- Added simulator Typer app as a subcommand group under the main CLI:
  - `fermware sim run ...`
- Added test coverage to ensure the nested command works.

## Files changed
- `projects/fermware-controller/src/fermware/cli.py`
- `projects/fermware-controller/tests/test_cli.py`

## Tests
- `pytest -q` (10 tests) ✅

## Commit
- `Expose simulator under main fermware CLI` (workspace git commit `1709335`)

## Usage
```bash
fermware --help
fermware sim --help
fermware sim run --duration-hours 0.001 --dt-seconds 1 --seed 0
```
