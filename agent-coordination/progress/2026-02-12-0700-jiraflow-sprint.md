# JiraFlow 15-min sprint — 2026-02-12 07:00 ET

## Goal
Quick reliability win: reduce synchronized retry spikes (“thundering herd”) in worker retry logic.

## Changes shipped
- Added jitter to `src/jiraflow/worker/utils.py::_retry_with_backoff()` delay calculation.
  - New param: `jitter_factor: float = 0.1`
  - Effective delay: `base + U(0, base * jitter_factor)`
  - Retry log now includes: `base_delay_seconds`, `jitter_seconds`, `delay_seconds`

## Test
- `uv run pytest -q` (full suite)
  - Result: **1303 passed, 447 skipped**

## Commit
- `927f85d` — `worker: add jitter to retry backoff to prevent thundering herd`

## Notes / next
- Consider wiring `jitter_factor` to env/config (e.g., `JIRAFLOW_RETRY_JITTER_FACTOR`) if we want runtime tuning.
