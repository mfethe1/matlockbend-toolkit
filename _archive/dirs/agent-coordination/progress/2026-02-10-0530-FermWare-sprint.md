# 2026-02-10 05:30 — FermWare (fermware-controller) — 15m sprint

## Goal
Add pre-commit automation so contributors run Ruff lint+format and basic hygiene checks before committing.

## Changes shipped
- Added `pre-commit` to dev dependencies.
- Added `projects/fermware-controller/.pre-commit-config.yaml` with:
  - `end-of-file-fixer`, `trailing-whitespace`, `check-yaml`, `check-toml`
  - `ruff --fix` and `ruff-format`
- Documented pre-commit setup in `README.md`.

## Verification
- `ruff check .`
- `ruff format . --check`
- `pytest` (12 tests)

## Notes
This is a quick win for code quality + consistency (reduces review churn and keeps formatting/linting deterministic).
