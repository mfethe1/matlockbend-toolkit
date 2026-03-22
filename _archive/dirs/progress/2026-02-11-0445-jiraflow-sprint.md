# 15-Minute Sprint — JiraFlow

**Time:** 2026-02-11 04:45 EST  
**Project:** JiraFlow (`jira_agent_local`)  
**Focus:** Pagination reliability for filtered list views

## Task Chosen
Fix a bug in pagination link generation where list filters/search query params were dropped from `self/next/prev/first/last` links.

## What I Shipped
### ✅ Code change
- Updated `src/jiraflow/api/pagination.py`:
  - `paginate()` now preserves existing request query params when generating page links.
  - Explicitly removes stale `sort_by` / `sort_order` when sorting is not requested in current params.

### ✅ Test coverage added
- New file: `tests/api/test_pagination.py`
  - `test_paginate_preserves_non_pagination_query_params_in_links`
  - `test_paginate_removes_stale_sort_fields_when_sort_not_requested`

## Why This Matters (Impact)
- Prevents filtered/searched ticket views from losing context when users click next/prev pages.
- Reduces UX friction during triage workflows and analytics browsing.
- Improves API contract consistency for frontend pagination components.

## Validation
```bash
source .venv/bin/activate && pytest -q tests/api/test_pagination.py
```
- Result: **2 passed**

## Commit
- **Hash:** `6c95145`
- **Message:** `fix(pagination): preserve filter query params in page links`
