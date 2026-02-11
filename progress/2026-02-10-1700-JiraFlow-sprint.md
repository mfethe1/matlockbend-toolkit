# 2026-02-10 17:00 — JiraFlow — 15-minute sprint

## Goal
Fix a subtle startup ordering bug: ensure **billing plan overrides** (env-driven) are applied **before background workers start**, so workers that reference billing config during import/startup see the correct plan settings.

## Change
- Moved `apply_plan_overrides(settings.billing)` to run immediately after the "Starting JiraFlow Agent" log line in `lifespan()`.
- Left a short note where the old block used to be, to avoid confusion.

## Files
- `src/jiraflow/api/app.py`

## Verification
- `python3 -m compileall -q src/jiraflow/api/app.py`
- `python3 -m compileall -q src/jiraflow`

## Git
- Commit: `c8ffac5` — "Apply billing plan overrides before starting workers"

## Notes / Next
- Consider pushing this to the shared remote used by the Railway deploy (if this local clone is the deploy source). If deploy is driven from the SMB-mounted repo, we should port this commit over (or set up a reliable local->remote push path).
