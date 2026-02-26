# 2026-02-10 07:45 — FermWare Controller — 15m Sprint

## Goal
Add fast, reliable smoke tests that ensure our published CLIs are runnable (prevents "installed but not runnable" regressions).

## Changes
- Added `tests/test_cli.py` using Typer `CliRunner`:
  - `fermware` with no args prints help and exits 0
  - `fermware --version` prints package version
  - `fermware sim run --summary-json` outputs valid JSON (tiny run, seeded)

## Commands run
- `pytest`

## Result
- All tests passing.
- Commit: `31b5451` — "fermware-controller: add CLI smoke tests"
