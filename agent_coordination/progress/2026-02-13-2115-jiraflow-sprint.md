# JiraFlow 15-min Sprint (2026-02-13 21:15 ET)

## Goal
Improve JiraFlow worker monitoring so `/health/worker` flags **stale** heartbeats (not just missing keys), reducing false-healthy cases when Redis expiry/TTL is misconfigured.

## Changes Shipped
- **Core health check:** `check_worker()` now computes `age_seconds` from the heartbeat payload (`ts`) and marks the worker **DEGRADED** if `age_seconds > health_check_interval * 2`.
- Adds `max_age_seconds` to returned details for observability.
- **Tests:** Added unit tests covering:
  - missing heartbeat -> degraded
  - stale heartbeat -> degraded
  - fresh heartbeat -> healthy

## Commands
- Tests: `uv run pytest -q tests/core/test_health_worker.py`

## Commit
- `b7fede2` — `health: treat stale worker heartbeat as degraded`
