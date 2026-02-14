# JiraFlow 15-min Sprint — 2026-02-12 14:01

## Goal
Add hard validation for notifications list pagination params (limit/offset) to prevent abusive/accidental large queries and ensure consistent API behavior.

## Changes Shipped
- Added FastAPI `Query(...)` constraints to `GET /api/v1/notifications`:
  - `limit`: `ge=1`, `le=200`
  - `offset`: `ge=0`, `le=10000`
- Added tests covering both invalid and valid pagination parameters.

## Test Run
- `uv run pytest -q tests/api/test_notifications.py`

## Commit
- `1868b00` — "Validate notifications pagination params"

## Files Modified
- `src/jiraflow/api/routes/notifications.py`
- `tests/api/test_notifications.py`
