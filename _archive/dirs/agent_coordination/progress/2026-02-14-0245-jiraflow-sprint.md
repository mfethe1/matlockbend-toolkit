# JiraFlow 15-min sprint — 2026-02-14 02:45 (America/Indianapolis)

## Goal
Fix the likely cause of **"worker heartbeat missing"** alerts: worker writes a TTL’d heartbeat key, but it wasn’t guaranteed to be scheduled periodically in ARQ.

## Change
- Bound ARQ-required settings attributes at import time:
  - `WorkerSettings.functions`
  - `WorkerSettings.cron_jobs` (schedules `WorkerSettings.health_check` based on `health_check_interval`)
- Added regression test to ensure the healthcheck cron job is present.

## Why
ARQ only runs periodic hooks if they’re included in `cron_jobs`. Without this, the worker could emit an initial heartbeat at startup, then stop after the Redis TTL expires — making `/api/v1/health/worker` report degraded.

## Tests
- `uv run pytest -q tests/test_worker_healthcheck_hook.py`

## Commit
- `e132dc6` — `worker: schedule ARQ health_check heartbeat cron`
