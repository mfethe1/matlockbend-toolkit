# 2026-02-14 18:00 — JiraFlow 15-min sprint

## Goal
Prevent external monitoring probes from getting rate-limited (429) by ensuring *all* health endpoints are excluded from rate limiting.

## Change shipped
Updated `RateLimitMiddleware` exclude list to include the full set of health/monitoring probe endpoints:
- `/version`, `/startup`
- `/health/worker`
- `/api/v1/version`, `/api/v1/startup`
- `/api/v1/health/worker`

File:
- `src/jiraflow/api/middleware/rate_limit.py`

## Why it matters
Health checks are used by:
- Railway / k8s / uptime monitors
- External alerting for worker stalls

If these endpoints are rate-limited, monitoring becomes noisy/unreliable and can mask real incidents.

## Tests
Could not run pytest locally from the system Python due to missing `pytest_asyncio` in the global environment.
(Repo appears to expect a project-managed venv; no `./venv*/bin/python` found on this host.)

## Git
- Commit: `f8f8f10` — "Exclude health endpoints from rate limiting"
