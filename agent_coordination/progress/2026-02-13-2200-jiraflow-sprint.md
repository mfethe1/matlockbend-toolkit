# 2026-02-13 22:00 — JiraFlow 15-min Sprint

## Goal
Make worker health debugging faster by improving CLI visibility into the Redis heartbeat (age/ttl/host/pid), and optionally fail CI/alerts when worker is degraded.

## Change
- Enhanced `jiraflow worker status` to use the shared `check_worker()` health check.
- Added:
  - `--output text|json` (default: text)
  - `--strict` to exit non-zero when heartbeat is missing/stale
- Text output now prints high-signal heartbeat fields when present: `age_seconds`, `redis_ttl_seconds`, `host`, `pid`, `queue`, `ts`.

## Files
- `src/jiraflow/cli/main.py`

## Tests
- `python3 -m compileall -q src/jiraflow/cli/main.py`

## Git
- Commit: `b848a71` — `cli: improve worker status with heartbeat age/ttl + strict/json`

## Usage
- `jiraflow worker status`
- `jiraflow worker status --output json`
- `jiraflow worker status --strict` (exit code 2 when degraded)
