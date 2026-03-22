# 15-min Sprint — JiraFlow — 2026-02-14 23:17 ET

## Goal
Fix a high-impact reliability bug: readiness checks (/ready) should not flap due to cached *optional* integration failures.

## What I shipped
- **Bug fix:** `HealthChecker.check_subset()` now uses the cached result *only after filtering* it down to the requested subset of checks.
  - Prevents `/ready` (core deps: DB/Redis/worker) from returning 503 because a cached full-health run saw an optional dependency (e.g., Stripe/GitHub/Jira) as unhealthy.
- **Test:** Added regression test ensuring subset readiness stays healthy even when an optional check is unhealthy in the cached full result.

## Files changed
- `src/jiraflow/core/health.py`
- `tests/core/test_health_subset_cache.py`

## Tests
- `uv run pytest -q tests/core/test_health_subset_cache.py`

## Commit
- `965039b fix(health): don't fail readiness due to cached optional checks`

## Impact
More stable Kubernetes/Railway health behavior: prevents unnecessary restarts and traffic removal when optional integrations flap.
