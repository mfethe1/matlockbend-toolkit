# 15-minute sprint — FermWare Controller (2026-02-10 02:03 ET)

## Goal
Fix a high-impact packaging issue: `pyproject.toml` defined console scripts (`fermware`, `fermware-sim`) but the referenced modules did not exist, meaning the package could install but the CLIs would fail at runtime.

## Shipped
- Added a working top-level Typer CLI: `src/fermware/cli.py`
  - Supports `--version`
  - Shows help and exits 0 when no subcommand is provided
- Added simulator Typer CLI: `src/fermware/simulator/cli.py`
  - `run` command to execute a quick fermentation simulation
  - Optional `--jsonl` output for streaming tag data
  - Optional `--seed` for reproducible runs
- Added tests to prevent regression: `tests/test_cli.py`
  - Verifies `fermware --version` prints package version
  - Verifies simulator CLI runs and prints a summary

## Verification
- `pytest` ✅ (7 tests passing)

## Commit
- `5ea7ffa` — `fermware-controller: add working Typer CLIs and tests`
