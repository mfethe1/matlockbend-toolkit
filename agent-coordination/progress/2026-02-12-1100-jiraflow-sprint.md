# JiraFlow Sprint — 2026-02-12 11:00 (15 min)

## Goal
Make `/api/v1/notifications/preferences` behave consistently in dev/demo by persisting updates (instead of always returning defaults), and fix naive UTC timestamps.

## Shipped
- Implemented a minimal **in-memory preferences store** for the notifications preferences endpoints:
  - `GET /notifications/preferences` now returns stored prefs for the (temporary) default user.
  - `PUT /notifications/preferences` now **merges partial updates** into existing prefs instead of resetting unspecified fields.
- Made `NotificationPreferences.updated_at` **timezone-aware** (`datetime.now(UTC)`), and ensure updates refresh `updated_at`.

## Tests
- Added tests to confirm:
  - partial updates merge and persist across calls
  - `updated_at` serializes as UTC and parses as timezone-aware
- Ran: `uv run pytest -q tests/api/test_notifications.py`

## Commit
- `de2eae2` — Persist notification preferences in-memory + timezone-aware updated_at

## Notes / Next
- This is intentionally a stopgap until auth + DB persistence is wired.
