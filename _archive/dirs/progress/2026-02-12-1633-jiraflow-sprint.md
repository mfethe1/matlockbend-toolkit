# JiraFlow 15-min Sprint — 2026-02-12 16:33 ET

## Goal
Remove Pydantic v2 deprecation warnings for class-based `Config` in bulk request models.

## Change shipped
- Migrated request models in `src/jiraflow/api/routes/bulk.py` from nested `class Config` to `model_config = ConfigDict(...)`.
- Added `ConfigDict` import.

## Why it matters
- Reduces noisy runtime/test warnings and keeps us compatible with Pydantic v3 removal timeline.
- Keeps OpenAPI examples intact.

## Validation
- `make test-fast` (pytest) ✅
  - 1317 passed / 447 skipped
  - warnings reduced (bulk.py PydanticDeprecatedSince20 warnings eliminated)

## Commit
- `b27bfc8` — `refactor: migrate bulk request models to ConfigDict`
