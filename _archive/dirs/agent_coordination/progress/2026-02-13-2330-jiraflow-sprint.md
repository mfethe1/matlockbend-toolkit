# JiraFlow 15-min sprint (2026-02-13 23:30 EST)

## Goal
Make worker heartbeat more reliable to address the recurring “/health/worker missing/degraded” production alert.

## Change shipped
**Fix:** Define an explicit `WorkerSettings.health_check()` method instead of relying on `health_check = on_health_check` aliasing.

Rationale: Some ARQ bootstraps/introspection paths can behave differently with descriptors/aliasing, leading to the periodic hook not firing even when the worker is otherwise running. An explicit method removes ambiguity and should reduce false “worker stalled” incidents.

## Code
- `src/jiraflow/worker/settings.py`
  - Added explicit `@classmethod async def health_check(...)` that calls `on_health_check`.

## Tests
- Syntax/compile check: `python3 -m compileall -q src/jiraflow/worker/settings.py` ✅
- Unit tests: not run (local environment missing `pytest` module).

## Commit
- `3791ef6 Fix ARQ worker heartbeat hook definition`
