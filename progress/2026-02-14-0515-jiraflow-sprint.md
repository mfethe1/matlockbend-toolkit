# JiraFlow 15-minute sprint — 2026-02-14 05:15 (ET)

## Goal
Improve observability of the JiraFlow background worker health so degraded `/health` is actionable (not just “key exists/missing”).

## Change shipped
Enhanced `check_worker()` health check to:
- Validate heartbeat **presence + freshness** (age in seconds)
- Handle **bytes/unreadable** values gracefully
- Return structured **details**: key, age_seconds, last_seen_epoch, freshness_threshold_seconds

## Why this matters (measurable impact)
When the worker heartbeat is missing or stale, `/health` now reports **why** (missing vs unreadable vs stale) and includes age metrics for faster diagnosis.

## Tests
- Added unit tests covering missing/fresh/unreadable heartbeat.

Command:
- `uv run pytest -q tests/test_worker_healthcheck.py`

## Files changed
- `src/jiraflow/core/health.py`
- `tests/test_worker_healthcheck.py`

## Commit
- `12766c7 health: validate worker heartbeat freshness`
