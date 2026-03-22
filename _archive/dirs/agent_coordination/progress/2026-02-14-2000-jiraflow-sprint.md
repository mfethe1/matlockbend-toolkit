# JiraFlow 15-min Sprint — 2026-02-14 20:00 (ET)

## Goal
Reduce flakiness in API health endpoint tests by removing hard dependency on a real Redis instance for worker-heartbeat checks.

## Change shipped
- Updated `tests/api/test_health.py` to **mock** `jiraflow.core.health.check_worker` for `/api/v1/health/worker` tests.
  - Keeps semantics identical (200 when healthy, 503 when degraded/unhealthy)
  - Avoids requiring Redis + TTL behavior in unit tests

## Tests
- `uv run pytest -q tests/api/test_health.py`

## Commit
- `0ca1da6` — `test: mock worker health endpoint (no Redis dependency)`

## Notes
This improves reliability of CI/local runs where Redis isn’t available, while still leaving the real integration behavior covered elsewhere (if desired) via separate integration tests.
