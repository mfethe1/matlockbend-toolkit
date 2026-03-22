# 2026-02-14 08:30 — JiraFlow 15-min sprint

## Goal
Reduce false alerts on `/health/worker` when the background worker is healthy but heartbeats are briefly delayed (deploy jitter / pauses).

## Change shipped
- **Adjusted worker heartbeat staleness cap** in `src/jiraflow/core/health.py`:
  - Old: `max_age = min(ttl_seconds * stale_factor, interval * 3)`
  - New: `max_age = min(ttl_seconds * stale_factor, interval * 4)`
  - Effect (default interval=30s, ttl_factor=4, stale_factor=0.9): stale threshold increases from **90s → 108s**, reducing false 503s.

## Tests
- Added `tests/core/test_worker_health_staleness.py` to lock in behavior.
- Ran: `source .venv/bin/activate && pytest -q tests/core/test_worker_health_staleness.py` (PASS)

## Commit
- `0eea01d` — `health: reduce false stale worker heartbeat alerts`
