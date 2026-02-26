# JiraFlow — 15-minute sprint (2026-02-14 16:30 ET)

## Goal
Improve reliability/observability of worker monitoring by ensuring we correctly classify **stale** worker heartbeats (Redis key present but old).

## Change shipped
- Added a missing test case for the `check_worker()` health check:
  - Verifies status becomes **DEGRADED** when the worker heartbeat timestamp is older than the freshness threshold.
  - Also tightened the existing "unreadable heartbeat" test to assert the emitted `details.key`.

Files:
- `tests/test_worker_healthcheck.py`

## Tests
- `./.venv/bin/python -m pytest -q tests/test_worker_healthcheck.py`

## Commit
- `test(health): cover stale worker heartbeat`
- SHA: `4c44523`

## Notes / Impact
This closes a small coverage gap for a real-world failure mode (stale heartbeat key). It helps prevent regressions where `/ready` might incorrectly report worker health when Redis contains an old value.
