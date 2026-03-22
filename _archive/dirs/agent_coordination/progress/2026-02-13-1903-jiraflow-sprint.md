# JiraFlow 15-minute sprint (2026-02-13 19:03 ET)

## Goal
Fix local dev friction: tests failed on this host because system Python is 3.14 but JiraFlow targets Python <3.14, and dev deps (e.g. pytest-asyncio) weren’t installed.

## Shipped
- Added `scripts/dev-venv.sh`:
  - Uses `uv venv --python 3.12 .venv`
  - Installs editable project with dev extras: `uv pip install -e .[dev]`
  - Rationale documented in-script
- Added `scripts/test.sh`:
  - Bootstraps `.venv` if missing
  - Runs `pytest -q` (supports extra args)
- Updated `docs/TROUBLESHOOTING.md` with recommended `./scripts/dev-venv.sh` flow and clarifies Python 3.11/3.12 target.

## Test
- `./scripts/test.sh tests/api/test_auth.py -q` (20 passed)

## Commit
- `ba59420` — `dev: add uv-based venv bootstrap + test runner`

## Next (optional)
- Add a `make test` / `make dev` wrapper (or document `PYTHON_VERSION=3.11 ./scripts/dev-venv.sh`).
- Consider adding CI check that validates `./scripts/test.sh` works end-to-end.
