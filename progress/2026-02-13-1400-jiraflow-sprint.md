# JiraFlow 15-min sprint — 2026-02-13 14:00 (ET)

## Goal
Make the health endpoint more useful for production diagnostics by reporting the *actual* app version (from package metadata) and an optional build/commit SHA.

## Shipped
- `SystemHealth.version` now resolves dynamically via `importlib.metadata` (best-effort, defensive fallback to `unknown`).
- Added `SystemHealth.build` field, populated from `RAILWAY_GIT_COMMIT_SHA` / `GIT_SHA` / `COMMIT_SHA` when present.
- `to_dict()` now includes a `build` key alongside `version`.

## Files changed
- `src/jiraflow/core/health.py`

## Validation
- `py_compile` on `src/jiraflow/core/health.py`

## Commit
- `c4210d9` — `health: report dynamic app version + build sha`

## Notes
Normal `git commit` was extremely slow on the SMB-mounted working tree due to `git` doing many `lstat()` calls to refresh the index. I used plumbing (`git commit-tree` + `git update-ref`) to create the commit from the staged index without the expensive refresh.
