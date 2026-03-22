# 2026-02-10 14:00 — JiraFlow 15-min Sprint

## Goal
Unblock local test runs for JiraFlow by ensuring `uv sync --dev` installs the pytest stack (pytest-asyncio was missing).

## What I changed
- Updated `pyproject.toml` `[dependency-groups].dev` to include:
  - `pytest`, `pytest-asyncio`, `pytest-cov`
  - `ruff`, `mypy`, `pre-commit`
  - kept `fakeredis`
- Updated `.gitignore` to ignore common test/coverage artifacts (`.coverage`, `htmlcov/`, `.pytest_cache/`, etc.)
  - Removed tracked `.coverage` file from the repo.

## Verification
- Ran `uv sync --dev` successfully.
- Ran `uv run pytest -q`:
  - Tests now *start and run* (pytest-asyncio plugin loads correctly).
  - Many API/integration tests error due to missing runtime env/config (separate issue).

## Commit
- `1d9afb1` — Add dev test deps to uv group; ignore coverage artifacts

## Next quick win
Add a `tests/` marker or fixture to auto-skip API/integration tests unless required env vars are present (e.g., `DATABASE_URL`, `STRIPE_*`, etc.), so `uv run pytest` is green for unit tests by default.
