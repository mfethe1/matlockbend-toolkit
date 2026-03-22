# JiraFlow 15-min Sprint — 2026-02-12 17:30 (America/Indianapolis)

## Goal
Make the **Notifications API** behave realistically in dev/demo by wiring it to the existing in-memory `NotificationManager` (instead of always returning empty lists / placeholder objects).

## Shipped
- **Backend:** `src/jiraflow/api/routes/notifications.py`
  - `/api/v1/notifications/test` now **creates an in-app notification** via `jiraflow.ux.notifications.notification_manager`
  - `/api/v1/notifications` now lists notifications from the in-memory store (supports `unread_only`, `category`, `limit`, `offset`)
  - `/unread-count`, `/{id}/read`, `/read-all`, `DELETE /{id}`, `DELETE /` now operate against the store
- **Core:** `src/jiraflow/ux/notifications.py`
  - Added `delete()` + `clear()` helpers to `NotificationManager`
- **Tests:** `tests/api/test_notifications.py`
  - Added coverage that `/notifications/test` creates a listable in-app notification and unread count updates after marking read

## Validation
- `python3 -m py_compile` on modified modules ✅
- `pytest` could not be run on this host because `pytest_asyncio` is missing from the environment.

## Commit
- `9fbf5d1` — Wire notifications API to in-memory notification manager
