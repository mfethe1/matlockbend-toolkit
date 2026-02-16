# JiraFlow 15-min Sprint — 2026-02-14 05:45 (ET)

## Goal
Unblock background processing + health reporting by making it explicit how to deploy the **ARQ worker** as a separate Railway service.

## Shipped
- Added `Dockerfile.worker` to build a worker image that runs:
  - `arq jiraflow.worker.settings.WorkerSettings`
- Added `RAILWAY_WORKER_SETUP.md` with:
  - Why `/ready` shows worker degraded when only web service is deployed
  - Recommended Railway multi-service setup
  - Local run + smoke test steps

## Tests
- `python3 -m compileall -q src/jiraflow` (syntax/compile check)

## Commit
- `6456053 docs/deploy: add Railway ARQ worker Dockerfile and setup guide`

## Next
- Create a `jiraflow-worker` service in Railway using `Dockerfile.worker` and copy env vars from web service.
- Verify `/ready` shows `worker: healthy` once the worker is running.
