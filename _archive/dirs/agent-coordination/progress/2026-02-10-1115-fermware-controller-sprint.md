# FermWare Controller — 15-min sprint (2026-02-10 11:15 ET)

## Goal
Ship a concrete, high-leverage quality/reliability improvement.

## What I did
- Added GitHub Actions CI workflow to run on PRs/pushes:
  - Ruff lint
  - Ruff format check
  - Mypy typecheck
  - Pytest
  - Matrix: Python 3.11/3.12/3.13
- Fixed Ruff lint failure in tests (`F401` unused import) so CI passes.

## Commands run
- `.venv/bin/python -m ruff check .`
- `.venv/bin/python -m ruff format . --check`
- `.venv/bin/python -m mypy src`
- `.venv/bin/python -m pytest -q`

## Result
- Local checks: all passed
- Tests: 14 passed

## Commit
- `bd0fd31` — `fermware-controller: add CI workflow and fix ruff lint`
