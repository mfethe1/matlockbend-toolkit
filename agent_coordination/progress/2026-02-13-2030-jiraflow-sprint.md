# JiraFlow 15-minute sprint — 2026-02-13 20:30 (America/Indianapolis)

## Goal
Improve observability for the "worker heartbeat missing" incident class by surfacing the worker heartbeat payload directly in the API health check details.

## Change shipped
- Enhanced `check_worker()` in `src/jiraflow/core/health.py`:
  - Uses `WorkerSettings.health_check_key` (avoids key-name drift)
  - Parses the worker’s Redis heartbeat JSON payload when present
  - Exposes debug fields in `/status` output (and other detailed health outputs):
    - `ts`, `host`, `pid`, `queue`, plus computed `age_seconds` when available
  - Keeps API functional semantics: missing heartbeat remains **DEGRADED** (API can still serve reads)

## Tests / validation
- `python3 -m compileall -q src/jiraflow/core/health.py`

## Commit
- `e437a73` — `health: surface worker heartbeat payload in health check`

## Notes
This makes it much faster to diagnose whether the worker is:
- not running at all (missing key)
- running on an unexpected host/queue
- flapping or misconfigured
