# JiraFlow 15-minute sprint (health endpoint compatibility)

## Goal
Ship a small, high-leverage reliability/ops improvement that helps monitoring clients and frontend diagnostics.

## Change
- Added **compat aliases**:
  - `GET /api/health` → same behavior as `GET /health`
  - `GET /api/ready` → same behavior as `GET /ready`
- Added **HEAD variants** for lightweight probing (no response body):
  - `HEAD /health`
  - `HEAD /ready`
  - `HEAD /api/health`
  - `HEAD /api/ready`

This aligns with existing docs references to `/api/health` and supports clients that prefer `HEAD` for cheap liveness checks.

## Tests
- `pytest -q tests/api/test_health.py`

## Commit
- `feat(health): add /api/health alias + HEAD probes` (753fe51)
