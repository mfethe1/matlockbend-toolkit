# JiraFlow 15-min sprint — 2026-02-14 01:30 (America/Indianapolis)

## Goal
Make worker heartbeat debugging faster (ops-friendly output) when using the JiraFlow CLI `health` command.

## Change shipped
- Enhanced `jiraflow health` CLI output for the worker check to include:
  - `age_seconds` (already present)
  - Redis key used (`redis_key`)
  - Worker identity info (`host`, `pid`, `queue`) when available
- Output format: `message | age=... | key=... | host=...,pid=...,queue=...`

## Why
We’ve seen “worker heartbeat missing/degraded” in production. When that happens, the fastest path to recovery is seeing *which* Redis key is being checked + *which* worker last wrote it (host/pid/queue) without needing to hit the permission-gated `/status` endpoint.

## Tests
- `./.venv/bin/python -m pytest -q tests/test_worker_healthcheck_hook.py`

## Commit
- `61f26f8` — `cli: enrich worker health output with heartbeat details`
