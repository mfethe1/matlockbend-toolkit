# 2026-02-14 18:30 — JiraFlow 15-min sprint

## Goal
Add coverage for JiraFlow `HealthChecker` status aggregation + caching behavior to prevent regressions in readiness/liveness signaling.

## Changes
- Added `tests/core/test_health_checker.py` covering:
  - critical UNHEALTHY => overall UNHEALTHY
  - non-critical UNHEALTHY => overall DEGRADED
  - critical UNKNOWN => overall UNHEALTHY (by design)
  - cache hit within TTL => check funcs not re-run

## Test
- `uv run pytest -q tests/core/test_health_checker.py`

## Commit
- `87fce7c` — `test: cover HealthChecker aggregation + cache`
