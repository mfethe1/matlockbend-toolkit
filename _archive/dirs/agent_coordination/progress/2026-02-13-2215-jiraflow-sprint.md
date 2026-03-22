# JiraFlow 15-min Sprint (2026-02-13 22:15 ET)

## Goal
Quick, concrete improvement to JiraFlow codebase with measurable impact.

## Change shipped
**ServiceRegistry made deterministic + testable**:
- Added `time_provider` injectable clock to `ServiceRegistry` (defaults to `utcnow`).
- Added `cleanup_once()` single-pass cleanup method.
- Refactored `_cleanup_loop()` to call `cleanup_once()`.

This makes registry behavior deterministic in tests and removes reliance on real wall-clock time.

## Why it matters
- Enables reliable unit tests around heartbeat timeout/deregistration behavior.
- Reduces flakiness in any future code that depends on registry cleanup.

## Tests
- Added `tests/maintenance/test_service_registry_cleanup.py` to validate:
  - mark instance UNHEALTHY after timeout
  - deregister after double-timeout

Attempted to run pytest, but local environment is missing `pytest_asyncio` (import error from `tests/conftest.py`).

## Commit
- `f5be98d` — `ServiceRegistry: inject time provider + cleanup_once for testability`
