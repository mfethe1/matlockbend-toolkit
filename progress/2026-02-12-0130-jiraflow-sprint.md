# 15-Minute Sprint — JiraFlow

**Time:** 2026-02-12 01:30 EST  
**Project:** JiraFlow  
**Focus:** API filtering correctness for dashboard/list endpoints

## What I shipped

Fixed a bug in pagination/filter dependency wiring where `updated_after` and `updated_before` were defined on `FilterParams` but never accepted/passed through by `get_filter_params()`.

### Code changes
- `src/jiraflow/api/pagination.py`
  - Added missing FastAPI query params:
    - `updated_after`
    - `updated_before`
  - Wired both values into returned `FilterParams`

### Test coverage
- `tests/api/test_pagination.py`
  - Added test to ensure `get_filter_params()` returns both updated date filters correctly.
  - Added test validating `paginate()` strips stale `sort_by/sort_order` query params when `sort_by` is not set in pagination params.

## Validation

Ran:
```bash
./.venv/bin/pytest -q tests/api/test_pagination.py
```

Result: **2 passed** ✅

## Commit

`6d2d653` — **fix(api): wire updated_* filter params in pagination dependency**

## Impact

- Restores expected updated-date filtering behavior for list endpoints.
- Prevents silent filter loss in API consumers (UI/reporting/search workflows).
- Improves regression safety with focused tests around pagination/filter utilities.
