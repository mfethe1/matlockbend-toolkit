# JiraFlow 15-min sprint — 2026-02-14 04:31 (America/Indianapolis)

## Goal
Fix likely root-cause of “worker heartbeat missing” in local/prod compose configs: ARQ worker command referenced a non-existent settings path.

## Change shipped
- Updated ARQ worker start command in:
  - `docker-compose.yml`
  - `docker-compose.prod.yml`
- Old: `arq jiraflow.worker.queue.WorkerSettings`
- New: `arq jiraflow.worker.settings.WorkerSettings`

## Why this matters
`jiraflow.worker.queue` is the API-side queue helper module and does **not** define `WorkerSettings`. Using it in the worker container can prevent ARQ from loading the correct settings, resulting in:
- worker not starting correctly, or
- periodic `health_check` cron not being registered,
which surfaces as `/api/v1/health/worker` → degraded (“worker heartbeat missing”).

## Tests
Not run in this sprint (module import requires env vars like `jwt_secret_key`).

## Commit
- `4f61065` — `fix(worker): correct ARQ WorkerSettings import path in docker-compose`
