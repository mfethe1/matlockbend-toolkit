# 2026-02-14 09:30 — JiraFlow 15-min sprint

## Goal
Add concrete regression coverage for the **ARQ worker heartbeat** wiring (a known production failure mode: worker starts but stops emitting Redis heartbeats after TTL).

## Change shipped
- Added `tests/worker/test_worker_heartbeat_settings.py`
  - Verifies `WorkerSettings.functions` is non-empty (ARQ task discovery)
  - Verifies `WorkerSettings.cron_jobs` is non-empty and includes `health_check`
  - Ensures `health_check(ctx)` signature is 1-arg
  - Ensures `health_check_keys()` includes the legacy fallback key (`jiraflow:worker:health`)

## Tests
- Attempted to run pytest, but local host Python/tooling is missing `pytest_asyncio` in the *system* pytest environment.
- Repo `pyproject.toml` declares dev deps, but the current host Python is 3.14 while JiraFlow declares `<3.14`, so a full sync/test run wasn’t viable inside this sprint.

## Commit
- `6f2a93b` — `test(worker): regression coverage for worker heartbeat cron binding`

## Next actions (if we do another sprint)
- Add a lightweight CI job / tox/uv python pin (3.12/3.13) so tests actually run on this host/CI.
- Add an integration-ish test for `health_check` writing both Redis keys (with a fake redis client).
