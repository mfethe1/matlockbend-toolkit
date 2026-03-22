# 2026-02-10 08:30 - FermWare Controller - 15m Sprint

## Goal
Enable consistent local/CI code-quality checks by adding a working pre-commit configuration (Ruff + basic hygiene hooks) and wiring it into the Makefile.

## Changes shipped
- Added `.pre-commit-config.yaml` with:
  - `pre-commit-hooks` (whitespace, YAML/TOML validation, large files guard)
  - `ruff` (auto-fix) + `ruff-format`
- Added `make precommit` target to install hooks
- Updated README to document `make precommit`

## Commands run
```bash
make bootstrap
make lint PYTHON=.venv/bin/python
make test PYTHON=.venv/bin/python
```

## Test results
- `pytest`: 11 passed
- `ruff check .`: all checks passed

## Notes / Next
- Next quick win: add a lightweight GitHub Actions workflow to run `ruff` + `pytest` on PRs.
