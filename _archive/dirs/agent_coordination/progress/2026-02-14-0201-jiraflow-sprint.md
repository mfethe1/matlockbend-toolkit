# JiraFlow 15-min Sprint — 2026-02-14 02:01 (America/Indianapolis)

## Goal
Reduce false "worker heartbeat missing" incidents by making the ARQ worker heartbeat write **best-effort** (never crash the worker loop on transient Redis write errors).

## Change
- **Worker heartbeat resilience:** wrap Redis `set` calls in try/except and log `worker_healthcheck_write_failed` warnings instead of raising.
- **Test coverage:** added regression test ensuring `on_health_check` does not raise when the first Redis write fails but subsequent writes succeed.

## Why this matters
The API health probe `/health/worker` relies on a recent Redis heartbeat. If the periodic `health_check` hook throws (e.g., a brief Redis hiccup), it can stop future heartbeats and create a sustained degraded state.

## Files
- `src/jiraflow/worker/settings.py`
- `tests/test_worker_healthcheck.py`

## Tests
- `./.venv/bin/python -m pytest -q tests/test_worker_healthcheck.py`

## Commit
- `de56ffc` — `worker: make heartbeat writes best-effort`
