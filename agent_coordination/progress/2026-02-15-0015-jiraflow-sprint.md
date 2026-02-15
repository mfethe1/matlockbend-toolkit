# JiraFlow — 15-minute sprint (2026-02-15 00:15 EST)

## Goal
Prevent the API from failing Kubernetes **startup probes** when the background worker heartbeat is degraded/missing.

## What shipped
- Changed health checker config so `worker` is **non-critical** (DB + Redis remain critical).
  - Rationale: the API can still serve reads even if the worker is temporarily down.
  - This aligns with the inline docs in `startup_check()`.
- Added a unit test asserting:
  - `worker` is not in `_critical_checks`
  - `startup_check()` succeeds when DB + Redis are healthy even if worker is degraded

## Files changed
- `src/jiraflow/core/health.py`
- `tests/core/test_health_checker_config.py`

## Notes
- Full test suite could not be executed locally because `pytest_asyncio` is missing in this host’s Python environment.
- Syntax/bytecode compile check passed via `python3 -m compileall`.

## Commit
- `1ac46dc` — `health: don't block startup on degraded worker heartbeat`
