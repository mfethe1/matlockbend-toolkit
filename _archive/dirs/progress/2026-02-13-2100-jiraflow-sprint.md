# JiraFlow 15-minute sprint — 2026-02-13 21:00 (America/Indianapolis)

## Goal
Fix likely root cause of "worker heartbeat missing" alerts by ensuring the ARQ periodic health hook actually runs.

## Change shipped
- **Worker heartbeat hook wiring:** ARQ expects a `health_check(ctx)` coroutine on the WorkerSettings.
  - JiraFlow implemented the logic as `on_health_check`, but that name is not guaranteed to be invoked by ARQ.
  - Added an explicit alias: `health_check = on_health_check` in `src/jiraflow/worker/settings.py`.

## Tests
- Added unit test to lock the contract:
  - `tests/worker/test_worker_healthcheck_hook.py`
  - Verified hook exists, is callable, and has signature `(ctx)`.

Command:
```bash
pytest -q tests/worker/test_worker_healthcheck_hook.py
```

## Commit
- `f657c1d` — Fix ARQ worker heartbeat hook (health_check alias)

## Expected impact
- Worker should refresh Redis key `jiraflow:worker:health` reliably.
- `/health/worker` should stop flapping/degrading when worker is alive.
- Monitoring becomes actionable: missing heartbeat should correlate to a truly down/stuck worker, not a miswired hook.
