# JiraFlow 15-min Sprint — 2026-02-12 20:01 ET

## Goal
Reduce Pydantic v2 deprecation noise (class-based `Config`) during tests/runtime, making logs cleaner and future-proofing for Pydantic v3.

## Shipped
Migrated a few BaseModel `class Config:` usages to Pydantic v2 `ConfigDict` / `model_config`:
- `src/jiraflow/ux/cli.py` (Command)
- `src/jiraflow/api/search.py` (FilterCondition, SearchQuery)
- `src/jiraflow/maintenance/migrations.py` (Migration)

## Tests
- `uv run -m pytest -q tests/core/test_code_review_pattern_analyzer.py`
  - ✅ Pass
  - Warnings reduced from 5 → 1 (remaining: passlib/crypt deprecation)

## Commit
- `d1e1de2 chore(pydantic): migrate model Config to ConfigDict`

## Notes / Follow-ups
- Remaining warning comes from `passlib` importing deprecated `crypt` (Python stdlib). Not urgent, but worth tracking for Python 3.13+.
- There are more `class Config:` occurrences across the repo; can batch-migrate to fully eliminate the warning class.
