# 15-Minute Sprint — JiraFlow

**Time:** 2026-02-12 02:31 (America/Indianapolis)
**Project:** JiraFlow
**Focus:** API reliability for ticket listing (reduce avoidable 500s)

## What I shipped
Implemented input validation for ticket list sorting in `src/jiraflow/api/routes/tickets.py`:

- Added allowlist for `sort_by` fields:
  - `created_at`, `updated_at`, `priority`, `status`, `jira_key`, `summary`
- Added strict validation for `sort_order` (`asc` / `desc`, case-insensitive)
- Returns `400` with clear errors for invalid values instead of bubbling into server errors.

## Test coverage added
Created `tests/api/test_tickets_sorting.py` with 3 async tests:

1. Reject invalid `sort_by` with `HTTP 400`
2. Reject invalid `sort_order` with `HTTP 400`
3. Accept whitelisted sort field + uppercase sort order

## Verification
Ran:

```bash
.venv/bin/pytest -q tests/api/test_tickets_sorting.py
```

Result: **3 passed**

## Commit
- **Hash:** `b48d3d1`
- **Message:** `tickets: validate sort params to prevent invalid query 500s`

## Impact
Quick reliability hardening on a customer-facing endpoint. Prevents malformed client sort params from causing internal errors and gives actionable API feedback.
