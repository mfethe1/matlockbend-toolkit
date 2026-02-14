# JiraFlow 15-min Sprint — 2026-02-10 14:45 ET

## Goal
Speed up repo-wide searches / reduce accidental noise in diffs by ignoring local-only artifacts (especially `backups/`).

## Change
- Updated `.gitignore` to exclude:
  - `backups/` (local dumps, shouldn't be scanned/committed)
  - `venv_mac/` (macOS local virtualenv)

## Why this matters
- `backups/` can be large and slows down common tooling (ripgrep, indexing, etc.).
- Reduces risk of accidentally committing sensitive dumps.

## Implementation
- File: `.gitignore`
- Commit: `51f8605` — `chore: ignore local backups and venv_mac`

## Verification
- No automated tests run (local pytest deps missing: `pytest_asyncio`).
- Change is limited to gitignore patterns only.

## Next
- Consider adding a short `CONTRIBUTING.md` note: keep large dumps in `backups/`.
