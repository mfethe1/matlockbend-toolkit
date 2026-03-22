# JiraFlow 15-min sprint (2026-02-12 17:45 ET)

## Goal
Remove recurring dev friction where running `pytest` directly uses a global interpreter and fails due to missing plugins (e.g. `pytest-asyncio`). Make the “right way” to run tests obvious + one command.

## Shipped
- Updated `README.md` with a clear note to run tests via `uv run ...` / `make ...` instead of calling `pytest` directly.
- Added `scripts/run-tests.sh` wrapper:
  - `./scripts/run-tests.sh` → full suite
  - `./scripts/run-tests.sh --fast` → skips integration + slow
  - hard-fails with a helpful message if `uv` isn’t installed

## Verification
- `make test-fast` (uv + pytest) ran successfully:
  - 1318 passed, 447 skipped, 2 deselected

## Commit
- `docs: clarify running tests via uv and add run-tests wrapper`
  - commit: `0fa4e94`

## Files changed
- `README.md`
- `scripts/run-tests.sh`
