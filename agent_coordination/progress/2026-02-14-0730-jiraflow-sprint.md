# JiraFlow 15-min sprint — 2026-02-14 07:30 ET

## Goal
Reduce false-positive "worker heartbeat missing/stale" alerts by making `/health/worker` staleness detection more tolerant of deploy jitter / pauses while still flagging truly wedged workers.

## Change
- Updated worker heartbeat staleness logic in `src/jiraflow/core/health.py`:
  - Introduced `health_check_stale_factor` (default `0.9`) as a fraction of the Redis heartbeat TTL.
  - New threshold: `max_age = min(ttl_seconds, max(interval*3, ttl_seconds*stale_factor))`.
  - Added `stale_factor` to details payload for easier debugging.
- Added `health_check_stale_factor = 0.9` to `src/jiraflow/worker/settings.py` with documentation.

## Tests
- `uv run pytest -q tests/api/test_worker_health_endpoint.py` (passes)

## Commit
- `48eafe9` — Relax worker heartbeat staleness threshold

## Notes
This should reduce flappy alerts where the key still exists (TTL hasn’t expired) but the worker is briefly delayed beyond `interval*3` seconds.
