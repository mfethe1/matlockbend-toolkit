# JiraFlow 15-min sprint — 2026-02-14 19:00 (America/Indianapolis)

## Goal
Make worker health-check cron scheduling more reliable by using ARQ-supported `second` parameter types.

## Change shipped
- Updated `src/jiraflow/worker/settings.py` `_build_cron_jobs()`:
  - Use `list(range(...))` instead of a `set` for `second=` (avoids ordering/serialization weirdness and matches ARQ’s expected types).
  - Use `second=0` (int) instead of `second={0}` for the once-per-minute fallback.

## Why it matters
Worker heartbeats are used by `/health/worker`. If the cron schedule silently fails due to parameter type mismatch, monitoring reports the worker as missing/degraded even when it’s alive.

## Verification
- `python3 -m py_compile src/jiraflow/worker/settings.py`

## Commit
- `d40a4b5` — Fix ARQ cron second param types for worker healthcheck
