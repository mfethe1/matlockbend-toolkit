# JiraFlow — 15m Sprint (2026-02-14 16:47 EST)

## Goal
Improve observability around the ARQ worker heartbeat so monitoring can distinguish “worker dead” vs “Redis heartbeat missing but worker still running”.

## Change shipped
- Enhanced `check_worker()` (`src/jiraflow/core/health.py`) to **fallback to the worker’s local heartbeat file** (`/tmp/jiraflow_worker_heartbeat`) when:
  - Redis heartbeat keys are missing, and
  - the local heartbeat timestamp is fresh.
- When the fallback triggers, `/health/worker` now returns **DEGRADED** with details including:
  - `local_heartbeat_path`
  - `local_heartbeat_ts`
  - `local_age_seconds`

Rationale: this provides actionable debugging signal during Redis hiccups or key-expiry issues while still indicating degraded state (since Redis liveness is the canonical heartbeat channel).

## Tests
- Could not run pytest in this environment: `pytest_asyncio` missing in the runner Python env.
- Sanity check: `python3 -m compileall -q src/jiraflow/core/health.py` ✅

## Commit
- `b755f7b` — `health: worker check falls back to local heartbeat file`
