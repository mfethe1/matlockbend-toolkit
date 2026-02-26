# JiraFlow 15-min sprint — 2026-02-14 17:02 (America/Indianapolis)

## Goal
Tighten API input validation for `/tickets/{ticket_id}/dispatch` so bad `priority`/`task_type` values fail fast (422) instead of silently defaulting.

## Change shipped
- Updated `DispatchRequest` model to use `typing.Literal` enums for:
  - `priority`: low|normal|medium|high|critical
  - `task_type`: fix_bug|implement_feature|refactor|write_tests|analyze|documentation
- Removed fallback `.get(..., default)` mapping logic; now uses direct dict indexing (values are guaranteed by Pydantic validation).
- Added unit tests validating that invalid values raise `pydantic.ValidationError`.

## Why it matters
- Prevents accidental/typo inputs from quietly dispatching the wrong work type/priority.
- Makes client-side mistakes obvious and debuggable.

## Tests
Attempted to run:
- `pytest -q tests/api/test_dispatch_request_validation.py`

Blocked by missing dev dependency in current environment:
- `ModuleNotFoundError: No module named 'pytest_asyncio'` (loaded by `tests/conftest.py`)

## Commit
- `a1d117a` — Validate dispatch request priority/task_type via Pydantic Literal
