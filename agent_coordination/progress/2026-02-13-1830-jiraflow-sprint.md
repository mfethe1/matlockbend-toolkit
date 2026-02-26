# JiraFlow 15-min Sprint — 2026-02-13 18:30 (America/Indianapolis)

## Goal
Quick win: reduce noisy Pydantic v2 deprecation warnings (class-based `Config`) for core API response envelopes.

## Change
- Migrated `src/jiraflow/api/responses.py` models from `class Config:` to Pydantic v2 `ConfigDict` via `model_config`:
  - `APIResponse`
  - `PaginatedResponse`
  - `ErrorResponse`
  - `BatchResponse`

## Why it matters
- These response envelope models are imported broadly across the API.
- Removes recurring `PydanticDeprecatedSince20` warnings during test runs and local dev, making real warnings easier to spot.

## Tests
- `uv run pytest -q tests/api/test_request_id.py`

## Commit
- `chore(api): migrate response models to Pydantic ConfigDict` (9a0a936)
