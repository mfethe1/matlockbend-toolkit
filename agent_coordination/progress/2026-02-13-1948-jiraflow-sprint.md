# JiraFlow 15-min sprint — 2026-02-13 19:48 (America/Indianapolis)

## Goal
Fix "worker heartbeat missing/degraded" health signal by ensuring the ARQ worker actually emits a heartbeat key in Redis.

## Change shipped
- Added `WorkerSettings.on_health_check()` hook to write a TTL’d heartbeat to Redis key `jiraflow:worker:health`.
- Called it once during `on_startup` (best-effort) to avoid flapping right after boot.

## Why
The API `/health` worker check and `jiraflow worker status` rely on the presence of `jiraflow:worker:health`, but the worker never refreshed it. This made monitoring show "degraded" even when jobs were running.

## Verification
- Local import/runtime sanity check via `uv run` with `AUTH_JWT_SECRET_KEY` set.
- Full pytest suite not runnable on this host right now because `pytest_asyncio` is missing (see `tests/conftest.py`).

## Commit
- `worker: emit Redis heartbeat key for health checks` (16c909f)
