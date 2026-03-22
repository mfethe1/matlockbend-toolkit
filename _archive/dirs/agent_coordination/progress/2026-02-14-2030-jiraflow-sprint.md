# 2026-02-14 20:30 — JiraFlow — 15-min sprint

## Goal
Make JiraFlow tests runnable + fix the worker-health/cron semantics regressions uncovered while running them.

## Shipped
- Added **uv-based test runner** (`scripts/run_tests_uv.sh`) and a backwards-compatible wrapper (`scripts/test.sh`).
- Updated README “Running Tests” to use the wrapper and explain the Python 3.11–3.13 constraint.
- Fixed worker health messaging so the **Redis-miss + fresh local heartbeat** case still includes the "No worker heartbeat" wording (improves clarity + stabilizes tests on machines with an existing `/tmp/jiraflow_worker_heartbeat`).
- Adjusted ARQ cron construction to pass `second` as a **set** (matches ARQ semantics + unit tests), and fallback now uses `{0}`.

## Evidence
- Targeted tests now pass:
  - `tests/core/test_health_worker.py::test_check_worker_missing_heartbeat`
  - `tests/worker/test_worker_settings.py::test_build_cron_jobs_supports_subminute_intervals`
  - `tests/worker/test_worker_settings.py::test_build_cron_jobs_falls_back_to_once_per_minute`

## Commit
- `74260a0` — `test: add uv-based runner + fix worker health/cron semantics`

## Notes / follow-ups
- The test runner currently recreates `.venv` each run due to `uv sync` behavior; acceptable for correctness, but we can optimize later (e.g., reuse `.venv`, or gate sync behind a hash check).
