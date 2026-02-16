# JiraFlow 15-min Sprint — 2026-02-12 16:00 (America/Indianapolis)

## Goal
Remove noisy `AsyncMock` “coroutine was never awaited” runtime warnings from the ticket sorting API tests.

## Change shipped
- Updated `tests/api/test_tickets_sorting.py` to:
  - Use a plain `MagicMock()` session object (non-awaitable)
  - Stub `session.execute` with `AsyncMock(...)` for the COUNT query
  - Keep the existing `AsyncMock(side_effect=...)` for the happy-path test

This keeps the test behavior identical while avoiding `AsyncMock`-session object warning noise.

## Tests
- `pytest -q tests/api/test_tickets_sorting.py`

## Commit
- `tests: avoid AsyncMock session warnings in ticket sorting` (1697162)
