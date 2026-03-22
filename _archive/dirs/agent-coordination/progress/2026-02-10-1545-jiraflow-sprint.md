# JiraFlow 15-min sprint — 2026-02-10 15:45 ET

## Goal
Fix failing unit test caused by missing `greenlet` dependency for SQLAlchemy async engine.

## What I changed
- Added `greenlet>=3.0.3` to `pyproject.toml` runtime dependencies.
  - Rationale: SQLAlchemy async engine path uses `greenlet_spawn`, which raises at runtime without `greenlet`.

## Test evidence
- Reproduced failure:
  - `pytest tests/core/test_indexes.py` failed with: `ValueError: the greenlet library is required to use this function. No module named 'greenlet'`.
- After fix:
  - `uv run pytest -q tests/core/test_indexes.py` ✅ (1 passed)

## Files touched
- `pyproject.toml`

## Next (if more time)
- Run a broader core suite (`pytest tests/core -q`) to confirm no other env-related issues.
- Consider adding a minimal CI check that asserts required DB deps are installed for asyncio tests.
