# JiraFlow — 15-min sprint (2026-02-14 20:45 ET)

## Goal
Increase reliability/observability coverage for the worker heartbeat so we don’t regress the “worker heartbeat missing” incident.

## Change shipped
Added unit tests validating the worker heartbeat’s **local file** fallback behavior:
- Writes the local heartbeat file (`WorkerSettings.health_check_file`) and uses the expected `Z`-suffixed timestamp.
- File write failures are **best-effort** and must not crash the periodic hook.

Files:
- `tests/test_worker_healthcheck.py`

## Tests
Ran:
- `.venv/bin/pytest -q tests/test_worker_healthcheck.py`

## Commit
- `53f5d42` — `test(worker): cover local heartbeat file + failure handling`
