# JiraFlow 15-min sprint — 2026-02-14 16:57 ET

## Goal
Fix/align unit tests with the worker heartbeat behavior (multi-key heartbeat writes) so CI doesn’t falsely fail after the worker health-check improvements.

## Change
- Updated `tests/test_worker_healthcheck.py` to assert that the worker healthcheck writes to **all** keys returned by `WorkerSettings.health_check_keys()` (env-scoped + legacy), and validates payload/TTL from the first call.

## Why it matters
Worker health is used for `/health/worker` probes and alerting. The worker now writes multiple heartbeat keys for env isolation + backward compatibility; tests needed to reflect the real behavior to prevent regressions and restore signal in CI.

## Tests
- `uv run pytest -q tests/test_worker_healthcheck.py`

## Commit
- `fcee790` — `test(worker): update healthcheck test for multi-key heartbeat`

## Files changed
- `tests/test_worker_healthcheck.py`
