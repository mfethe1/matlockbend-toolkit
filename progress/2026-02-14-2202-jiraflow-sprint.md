# JiraFlow 15-minute sprint — 2026-02-14 22:02 (America/Indianapolis)

## Goal
Make health endpoints more reliable + consistent for frontend/API consumers.

## Changes shipped
1. **Expose health endpoints under `/api/v1/*`** (e.g. `/api/v1/health`, `/api/v1/ready`, `/api/v1/status`, `/api/v1/version`) for frontend/API consistency.
2. **Make readiness checks core-only** (DB/Redis/worker) so optional external integrations (Jira/GitHub/Stripe/etc.) don’t flap container readiness.
   - Added `HealthChecker.check_subset()`
   - Updated `/ready` and HEAD `/ready` to use the subset.

## Tests
- `uv run -m pytest -q tests/api/test_health.py tests/test_worker_healthcheck.py`

## Commit
- `c93e1ff` — `health: add /api/v1 health routes + core-only readiness checks`

## Notes
This should reduce false “not ready” conditions and makes it easier for the frontend to hit a single API prefix.
