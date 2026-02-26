# JiraFlow — 15-minute sprint (2026-02-15 03:45 ET)

## Goal
Add a regression test to ensure JiraFlow’s `/api/v1/health/worker` logic can surface *local heartbeat* signal when Redis is missing the heartbeat key.

This reduces false “worker missing” alerts during brief Redis hiccups.

## What shipped
- **New test:** `tests/core/test_health_worker_local_fallback.py`
  - Mocks Redis client as empty/missing heartbeat
  - Writes a fresh local heartbeat timestamp file
  - Asserts `check_worker()` returns **DEGRADED** with a message indicating local heartbeat is fresh and includes `local_heartbeat_path` + `local_heartbeat_ts` in details

## Commands
- `uv run pytest -q tests/core/test_health_worker_local_fallback.py`

## Commit
- `a11fd4c` — `test: cover worker health local heartbeat fallback`
