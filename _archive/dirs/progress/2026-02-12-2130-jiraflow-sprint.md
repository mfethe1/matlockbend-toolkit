# JiraFlow 15-min sprint (2026-02-12 21:30 ET)

## Goal
Reduce onboarding friction for new devs running tests locally (common failure: missing `pytest-asyncio` when running `pytest` outside the repo’s uv env).

## Shipped
- Added `make bootstrap` target:
  - runs `uv sync --group dev`
  - creates `.env` from `.env.example` if missing
- Documented `make bootstrap` in README.

## Commands run
- `uv sync --group dev`
- `uv run pytest -q` (full suite) ✅
- `make test-fast` ✅

## Commit
- `e68e471` — `dev: add make bootstrap target`

## Notes / next
- Consider adding the same `make bootstrap` helper to other repos (FermWare/Nexus) for consistent DX.
