# JiraFlow 15-min sprint (2026-02-12 12:32 ET)

## Goal
Reduce contributor friction when running tests locally (common failure: running system `pytest` without dev deps like `pytest-asyncio`).

## Shipped
- Added `scripts/pytest.sh` wrapper that runs `uv run pytest ...` and prints a clear error if `uv` is missing.
- Updated `CONTRIBUTING.md` testing section to recommend `make sync`, `make test-fast`, `make test`, and `uv run pytest` (and documented the wrapper).

## Verification
- Ran `make test-fast` (uv + pytest) successfully.
  - Result: `1294 passed, 447 skipped, 2 deselected`.

## Git
- Commit: `3e4df8a` — `dev: add uv pytest wrapper + test docs`

## Notes / Next
- Optional follow-up: add a short "Quickstart" in README pointing to `make sync` + `make test-fast`.
