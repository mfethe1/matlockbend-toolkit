# JiraFlow 15-min sprint — 2026-02-15 00:45

## Goal
Add quick, concrete test coverage around the ARQ worker heartbeat configuration (TTL + env-scoped Redis keys) to prevent regressions that would silently break `/health/worker` monitoring.

## Changes
- Added `tests/test_worker_settings.py`
  - Validates default heartbeat TTL calculation (`interval * ttl_factor`).
  - Ensures a sane minimum TTL (>= 30s) even under extremely low interval/factor.
  - Confirms env-scoped heartbeat key is generated first (e.g., `jiraflow:staging:worker:health`) and legacy key remains included.

## Tests
- `uv run pytest -q tests/test_worker_settings.py`

## Commit
- `7d80336` — `test(worker): cover heartbeat TTL + redis key scoping`

## Notes / Impact
These tests harden the worker heartbeat/health-check surface area that has been a recurring ops pain point (false "worker missing" alerts and key-collision risk across envs).
