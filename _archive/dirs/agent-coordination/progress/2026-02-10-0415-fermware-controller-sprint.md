# 15-min Sprint — FermWare Controller — 2026-02-10 04:15 ET

## Goal
Quick win to reduce friction + repo noise: make local dev/test runs repeatable and keep tool caches out of git.

## Shipped
- Added `.gitignore` (Python caches, tool caches, venv, build artifacts).
- Added `Makefile` with `dev/test/lint/format/clean` targets.
- Updated `README.md` to reference `make dev` + `make test`.

## Verification
- Created/used `.venv` and installed editable deps (`pip install -e '.[dev]'`).
- `pytest -q` → **12 passed**.

## Next (if time)
- Add CI (GitHub Actions) to run `make test` on push.
- Add `pre-commit` config to enforce ruff formatting/lint.
