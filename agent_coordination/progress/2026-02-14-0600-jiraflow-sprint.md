# JiraFlow 15-min Sprint — 2026-02-14 06:00 (ET)

## Goal
Small reliability/observability win: avoid confusing negative Redis TTL values (e.g. `-2` for missing key) in worker heartbeat health output.

## Change shipped
- `check_worker()` now normalizes Redis TTL values:
  - If Redis returns `-2` (missing) or `-1` (no expiry), we omit `redis_ttl_seconds` from the health details instead of reporting a negative number.
- Updated/strengthened unit test to assert we don’t include `redis_ttl_seconds` when heartbeat key is missing.

## Why it matters
When the worker heartbeat is missing, Redis TTL semantics produce negative values that look like a bug to operators/alerts. This makes `/api/v1/health/worker` and `jiraflow worker status` output clearer during incidents.

## Tests
- Ran: `pytest -q tests/core/test_health_worker.py::test_check_worker_missing_heartbeat`

## Commit
- `health: hide negative redis TTL in worker heartbeat status`
