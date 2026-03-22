# JiraFlow — 15-min sprint (2026-02-15 00:02 ET)

## Goal
Prevent Kubernetes **startup probe** from failing when *non-blocking* dependencies are degraded (e.g., worker heartbeat or external APIs), which can cause unnecessary restart loops / deployment flaps.

## Change shipped
- Updated `HealthChecker.startup_check()` to require only **critical checks** to be `HEALTHY`.
- Rationale: startup probe should answer “can the API container start?”, not “is every optional integration perfect?”

### Code
- `src/jiraflow/core/health.py`

## Test run
- `./.venv/bin/python -m pytest -q tests/api/test_health.py::TestHealthEndpoints::test_startup_check`

## Commit
- `58ddddc` — `health: make startup probe require only critical checks`

## Notes / Impact
- Reduces risk of k8s startup-probe flapping during deploys when worker/external APIs are temporarily degraded.
- Readiness/liveness semantics remain unchanged.
