# JiraFlow Sprint (15 min)
**When:** 2026-02-14 00:30 America/Indianapolis
**Project:** JiraFlow (`jira_agent_local`)

## Goal
Unbreak/modernize the worker heartbeat healthcheck test so it matches current production behavior (env-scoped Redis heartbeat key + legacy fallback).

## Change shipped
- Updated `tests/api/test_worker_health_endpoint.py` to accept either Redis heartbeat key returned by `WorkerSettings.health_check_keys()` (env-scoped first, legacy fallback).
- Added a small assertion that `redis_keys_tried` is included in the response details for better observability.

## Why it matters
We rely on `/health/worker` to detect “background worker stalled” incidents. Tests that hard-code the legacy key can fail after the env-scoped key change, reducing confidence in monitoring and deploys.

## Tests
- `./.venv/bin/pytest -q tests/api/test_worker_health_endpoint.py`

## Commit
- `606b7be` — Fix worker health endpoint test for env-scoped heartbeat key
