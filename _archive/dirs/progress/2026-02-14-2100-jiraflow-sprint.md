# 2026-02-14 21:00 — JiraFlow — 15m Sprint

## Goal
Make the API `/status` worker health check more resilient by handling cases where Redis cache isn’t initialized (CLI/odd startup contexts), preventing noisy false-unhealthy reports.

## Change
- Updated `check_worker()` to:
  - Attempt `cache.init()` if `cache.client` isn’t initialized yet.
  - Continue with normal heartbeat presence + freshness validation.
- Added test coverage for the new behavior.

## Files
- `src/jiraflow/core/health.py`
- `tests/test_worker_healthcheck.py`

## Tests
- `uv run pytest -q tests/test_worker_healthcheck.py`

## Commit
- `health: make worker check initialize cache defensively` (205679c)
