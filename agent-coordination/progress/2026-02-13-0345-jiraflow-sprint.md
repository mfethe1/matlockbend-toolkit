# JiraFlow 15-minute sprint — 2026-02-13 03:45 (America/Indianapolis)

## Goal
Tighten API validation for notification quiet-hours preferences to prevent partial configuration (start without end, end without start) and avoid ambiguous UX.

## Changes shipped
- Added Pydantic v2 `model_validator` to `UpdatePreferencesRequest`:
  - Requires `quiet_hours_start` and `quiet_hours_end` be provided together.
  - Rejects `quiet_hours_start == quiet_hours_end`.
- Added/updated tests to cover:
  - Missing start/end pair rejection (422)
  - Equal start/end rejection (422)
  - Updated partial-update persistence test to set both fields.

## Test
- `uv run pytest -q tests/api/test_notifications.py`

## Commit
- `b7e2441` — Validate quiet hours preferences require start/end pair
