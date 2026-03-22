# JiraFlow 15-minute sprint — 2026-02-14 01:45 (America/Indianapolis)

## Goal
Quick ops-quality win: make `jiraflow worker start --concurrency N` actually affect ARQ worker concurrency.

## Change shipped
- Wired the CLI `--concurrency/-c` flag to ARQ’s `WorkerSettings.max_jobs` before invoking `run_worker()`.
  - This lets operators adjust worker concurrency without code edits.

## Tests
- `pytest -q tests/test_worker_healthcheck.py tests/test_worker_healthcheck_hook.py`

## Commit
- `d23cdfa` — `cli: wire worker start concurrency to ARQ max_jobs`

## Notes / Impact
- Reduces confusion during incidents where the worker appears slow/stalled due to under-provisioned concurrency.
- Makes it easier to experiment with throughput in staging/prod when you can access the worker process.
