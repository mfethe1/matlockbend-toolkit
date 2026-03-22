# JiraFlow — 15-minute sprint (2026-02-14 17:30 ET)

## Goal
Fix misleading worker job completion logging: ARQ jobs often return `None` on success, but our log logic treated `result is not None` as success.

## Change shipped
- Updated `WorkerSettings.on_job_end()` to determine `success` based on absence of `exception`/`error` in `ctx`.
- Added `error` field to the `job_completed` log event for easier debugging.

## Files
- `src/jiraflow/worker/settings.py`

## Verification
- `python3 -m compileall -q src/jiraflow/worker/settings.py`

## Commit
- `1a188d8` — Fix worker job_completed success detection
