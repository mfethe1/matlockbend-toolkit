# JiraFlow — 15-minute sprint (2026-02-13 21:45 ET)

## Goal
Make `/health/worker` resilient during early boot / standalone calls by ensuring Redis cache is initialized before accessing `cache.client`.

## Change
- **Fix:** `check_worker()` now attempts to access `cache.client` and, if it raises `RuntimeError` (cache not initialized), calls `cache.init()` before reading the worker heartbeat key.
- This prevents false **UNHEALTHY** responses caused by initialization order rather than actual worker failure.

## Files touched
- `jira_agent_local/src/jiraflow/core/health.py`

## Tests / Validation
- `python3 -m compileall -q src/jiraflow/core/health.py`

## Commit
- `fd35933` — Fix /health/worker when cache not initialized
