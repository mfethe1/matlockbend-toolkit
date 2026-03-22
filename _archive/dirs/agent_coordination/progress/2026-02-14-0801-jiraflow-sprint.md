# JiraFlow — 15-minute sprint (2026-02-14 08:01 ET)

## Goal
Prevent regressions in the **ARQ worker heartbeat** system (which previously caused a production incident: worker runs but stops emitting Redis heartbeat because `cron_jobs` wasn’t wired).

## Change shipped
- Added regression test `tests/worker/test_worker_settings_heartbeat.py` asserting:
  - `WorkerSettings.functions` is bound + non-empty at import time
  - `WorkerSettings.cron_jobs` is bound + non-empty at import time
  - At least one cron job runs `WorkerSettings.health_check`

## Tests
- Ran:
  - `./.venv/bin/python -m pytest -q tests/worker/test_worker_settings_heartbeat.py`

## Commit
- `2684ee0` — `test(worker): assert health_check cron is wired`

## Notes / Next
- This is a guardrail for the known “worker heartbeat missing” class of outage.
- Next likely follow-up: wire a CLI or Railway deploy check that hits `/api/v1/health/worker` and alerts when 503.
