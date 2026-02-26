# JiraFlow 15-minute sprint — 2026-02-14 04:00 (America/Indianapolis)

## Goal
Add concrete test coverage for the worker heartbeat monitoring endpoint so we can catch regressions and confidently alert on worker stalls.

## Shipped
- Added tests for `/api/v1/health/worker`:
  - Returns **503** (degraded/unhealthy) when no heartbeat exists in Redis.
  - Returns **200** (healthy) when a fresh heartbeat payload is present.

## Why it matters
Worker heartbeat missing/degraded was previously noted as a production concern. This test suite hardens the monitoring surface and makes future refactors of worker/redis health logic safer.

## How to run
```bash
cd jira_agent_local
uv run pytest -q tests/api/test_health.py
```

## Commit
- `f37abd3` — test: cover worker heartbeat health endpoint
