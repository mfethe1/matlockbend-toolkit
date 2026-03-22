# JiraFlow 15-minute sprint — 2026-02-14 02:15 (America/Indianapolis)

## Goal
Quick win that hardens monitoring around the "worker heartbeat missing" class of incidents.

## Change shipped
- Improved test harness for worker-heartbeat health checks.
- Added regression test ensuring `check_worker()` prefers the env-scoped Redis heartbeat key over the legacy key when both exist (and that the code tries keys in the intended order).

## Why it matters
Prevents silent regressions where the API health endpoint could read the wrong heartbeat key and falsely report the worker as down (or vice versa) in multi-env / shared-Redis deployments.

## Tests
- `uv run pytest -q tests/core/test_health_worker.py`

## Commit
- `40c4c3b` — `test(health): assert worker heartbeat key priority`

## Next (if time)
- Confirm production `/api/v1/health/worker` is checking the env-scoped key first (now guarded by tests).
- Add a small ops doc snippet: which Redis keys to inspect during an outage.
