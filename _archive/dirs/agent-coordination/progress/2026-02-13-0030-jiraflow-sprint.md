# JiraFlow 15-min sprint — 2026-02-13 00:30 (America/Indianapolis)

## Goal
Add concrete test coverage for monitoring endpoints so we don’t regress dashboard/ops visibility.

## Shipped
- Added async tests for:
  - `GET /metrics` with empty circuits (should be overall `healthy`)
  - `GET /metrics` with an `open` circuit (should be overall `unhealthy` + 100% failure rate)
  - `GET /circuits` listing open circuits correctly

## Commands
- `uv run pytest -q tests/api/test_health_metrics.py`

## Commit
- `bd8ba83` — `test(api): cover health metrics and circuits endpoints`

## Notes
- Tests patch `jiraflow.resilience.circuit_breaker.circuit_breakers.get_all_stats` and use lightweight fake stats objects.
