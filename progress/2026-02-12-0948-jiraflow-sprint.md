# 2026-02-12 09:48 EST — JiraFlow — 15m Sprint

## Goal
Remove dev friction + speed up iteration: add `make test-fast` and `make ci` targets so engineers can run a quick suite (skip integration + slow) and a CI-like local check.

## Changes Shipped
- `Makefile`
  - Added `test-fast` target: `uv run pytest -q --ignore=tests/integration -m "not slow"`
  - Added `ci` target: `lint + typecheck + test-fast`
  - Updated `help` output accordingly
- `README.md`
  - Documented the new Makefile helpers (`make test-fast`, `make ci`)

## Tests
- `uv run pytest -q --ignore=tests/integration -m "not slow"` (via `make test-fast`) ✅

## Commit
- `4271ed9` — `dev: add make test-fast and ci targets`

## Notes
- Full suite still available via `make test`.
