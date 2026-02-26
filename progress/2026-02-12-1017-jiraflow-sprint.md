# JiraFlow — 15-min sprint (2026-02-12 10:17 ET)

## Goal
Quick code-quality win: remove FastAPI deprecation warning for `Query(..., regex=...)` by switching to `pattern=`.

## Change shipped
- Updated pagination dependency param validation:
  - `sort_order: Query(..., regex=...)` → `Query(..., pattern=...)`
  - File: `src/jiraflow/api/pagination.py`

## Why
FastAPI deprecated `regex` in favor of `pattern`. This cleans up warning noise and keeps us forward-compatible.

## Tests
- `uv run pytest -q tests/api/test_pagination.py tests/api/test_tickets_sorting.py`

## Git
- Commit: `a65a5eb` — "Fix FastAPI Query pattern deprecation"
