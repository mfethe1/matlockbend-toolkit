# JiraFlow — 15-min Sprint (2026-02-12 19:15 EST)

## Goal
Quick reliability/consistency win: eliminate naive datetimes in UX notification model so API responses don’t need to patch tzinfo.

## Changes Shipped
- Made `Notification.created_at` timezone-aware (`datetime.now(UTC)` instead of `datetime.utcnow`).
  - File: `src/jiraflow/ux/notifications.py`
- Added regression assertion that `created_at` returned by `/notifications` serializes with timezone.
  - File: `tests/api/test_notifications.py`

## Tests
- Attempted: `pytest tests/api/test_notifications.py`
- Result: cannot run locally because dev dependency `pytest-asyncio` is missing (conftest raises explicit error). Recommend: `uv sync --group dev`.

## Commit
- `c5ac5d8` — Make notifications timestamps timezone-aware
