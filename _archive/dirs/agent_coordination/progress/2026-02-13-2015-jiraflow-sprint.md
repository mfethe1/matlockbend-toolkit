# JiraFlow 15-min sprint — 2026-02-13 20:15 (America/Indianapolis)

## Goal
Improve worker heartbeat observability so we can debug the “worker heartbeat missing/degraded” alert faster.

## Change shipped
- Enriched the Redis worker healthcheck payload (`jiraflow:worker:health`) from a raw ISO timestamp to a compact JSON blob:
  - `ts` (UTC ISO timestamp)
  - `host` (hostname)
  - `pid` (process id)
  - `queue` (ARQ queue name)

This keeps the same key/TTL behavior but makes it obvious *which* worker last wrote the heartbeat.

## Tests
- `uv run pytest -q tests/test_worker_healthcheck.py tests/maintenance/test_service_registry_heartbeat.py`

## Commit
- `89f3968 worker: enrich healthcheck heartbeat payload`

## Notes / Next
- If the prod API `/health` endpoint is parsing the heartbeat value as a timestamp string, it may need to be updated to tolerate JSON. (Search for `jiraflow:worker:health` usage.)
