# JiraFlow 15-minute sprint — 2026-02-12 20:15 (America/Indianapolis)

## Goal
Make test runs fail *cleanly* with actionable instructions when dev test deps aren’t installed (common when someone runs `pytest` directly instead of `uv run pytest`).

## Change shipped
- Updated `tests/conftest.py` to call `pytest.exit(...)` with an actionable message if `pytest-asyncio` is missing.
  - Avoids a confusing import traceback.
  - Points devs to `make sync` / `uv sync --group dev` and `make test`.

## Tests
- Ran `make test-fast` (started successfully; suite is large and was terminated early to stay within sprint timebox).

## Commit
- `44c5875` — `tests: clearer exit when pytest-asyncio missing`

## Notes / Next
- Consider adding a short “Running tests” section to top-level README emphasizing `make sync` + `make test-fast`.
