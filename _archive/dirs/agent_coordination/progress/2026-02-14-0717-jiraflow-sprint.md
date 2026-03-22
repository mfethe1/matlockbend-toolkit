# JiraFlow 15-minute sprint (2026-02-14 07:17 ET)

## Goal
Improve worker heartbeat observability so "worker stalled" incidents are easier to debug.

## Change shipped
Enriched the ARQ worker Redis heartbeat payload to include:
- `env`
- `version`
- `build_sha`
- Explicit `ts` with `Z` suffix (UTC)

This makes `/health/worker` (and any Redis inspection) immediately show which deploy/environment is emitting the heartbeat.

## Files changed
- `src/jiraflow/worker/settings.py`

## Tests
- Ran full suite: `./.venv/bin/python -m pytest -q` (passed)

## Commit
- `c9ac38c` — `worker: enrich heartbeat payload with env/version/build_sha`

## Notes / Follow-ups
- If production still reports missing heartbeat, next step is to confirm the worker process is running and has Redis connectivity; the heartbeat payload now includes enough context to differentiate mixed env/Redis wiring issues.
