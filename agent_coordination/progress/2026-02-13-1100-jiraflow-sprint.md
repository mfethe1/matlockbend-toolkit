# JiraFlow — 15-minute coding sprint (2026-02-13 11:00 ET)

## Goal
Make running the JiraFlow test suite reliable by ensuring it uses the uv-managed environment *with dev dependencies* (e.g., pytest-asyncio).

## Change shipped
- Updated `scripts/test.sh` to run:
  - `uv run --dev pytest ...`
  - (Instead of `uv run pytest ...`, which can miss dev deps and fail with `ModuleNotFoundError: pytest_asyncio` when using a non-uv Python)

## Verification
- Ran: `./scripts/test.sh -q`
- Result: tests started successfully under uv + dev deps (pytest-asyncio plugin loaded). Suite later hit unrelated failures/errors, but the original blocker (missing pytest-asyncio) is fixed.

## Commit
- `de0dde5` — `test: run pytest with uv --dev`

## Notes / Next follow-up
- There are existing failing/erroring tests (e.g., `tests/api/test_workflows.py` and some billing/config tests). Those look environment/config dependent and need a separate focused pass.
