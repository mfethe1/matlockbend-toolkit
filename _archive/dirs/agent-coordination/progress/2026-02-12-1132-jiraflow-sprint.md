# JiraFlow 15-min Sprint (2026-02-12 11:32 ET)

## Goal
Increase confidence in production monitoring endpoints by expanding automated coverage for health probes.

## Shipped
- Added test coverage for:
  - `/ready` (200 when HEALTHY/DEGRADED; 503 when UNHEALTHY)
  - `/startup` (503 while starting; 200 when started)
  - `/version` (has `name`, `version`, `environment`)
- Used `AsyncMock` to properly patch async health-check methods.

## Commands
- `uv run pytest -q tests/api/test_health.py`

## Results
- ✅ 5 tests passed

## Commit
- `efdd37c` — `test: expand health endpoint coverage`
