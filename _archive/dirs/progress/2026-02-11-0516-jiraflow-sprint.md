# 15-Minute Sprint — JiraFlow

## Objective
Reduce Pydantic v2 deprecation risk on API response envelopes used across endpoints while adding regression coverage.

## Shipped
- Migrated `src/jiraflow/api/responses.py` from legacy inner `Config` classes to `ConfigDict` + `model_config` for:
  - `APIResponse`
  - `PaginatedResponse`
  - `ErrorResponse`
  - `BatchResponse`
- Added new test module: `tests/api/test_responses.py`
  - Verifies OpenAPI `example` metadata still present in JSON schema for all core response envelopes.
  - Verifies `paginated()` helper computes navigation flags correctly.
  - Verifies `batch_result()` summary and count properties remain correct.

## Validation
```bash
source .venv/bin/activate && pytest -q tests/api/test_responses.py
# 3 passed
```

## Impact
- Removes deprecated Pydantic v1 config pattern from a shared API contract module.
- Preserves docs/schema examples consumed by clients and API docs.
- Adds focused regression tests to prevent silent API envelope contract drift.
