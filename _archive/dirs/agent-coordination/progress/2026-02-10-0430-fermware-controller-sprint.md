# 15-min Sprint — FermWare Controller (2026-02-10 04:30 ET)

## Goal
Quick, shippable code-quality win: add a consistent type-checking workflow so we can catch regressions earlier without slowing iteration.

## Changes Shipped
- Added `typecheck` target to `Makefile` (`make typecheck` runs `mypy src`).
- Added a minimal `[tool.mypy]` config in `pyproject.toml`:
  - `warn_return_any = true`
  - `warn_unused_configs = true`
  - `ignore_missing_imports = true` (keeps mypy practical early on)

## Verification
Ran locally in `.venv`:
- `make lint` (ruff) ✅
- `make typecheck` (mypy) ✅
- `make test` (pytest) ✅ (12 passed)

## Files Touched
- `projects/fermware-controller/Makefile`
- `projects/fermware-controller/pyproject.toml`

## Next (if we do another sprint)
- Add a `ci` target (`lint + typecheck + test`) and/or a GitHub Actions workflow to run on push/PR.
- Tighten mypy over time (remove `ignore_missing_imports` as we add stubs / typed wrappers).
