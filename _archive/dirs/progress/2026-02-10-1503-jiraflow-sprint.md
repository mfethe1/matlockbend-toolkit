# JiraFlow — Sprint (2026-02-10-1503)

## Objective
Fix sync-edrive-repo.sh rsync flag compatibility on macOS

## Plan (15 min)
- [x] Pick one concrete change: make repo-sync script work on macOS default rsync
- [x] Implement
- [x] Run basic checks (bash -n, help output)
- [x] Commit

## Changes Made
- Updated `scripts/sync-edrive-repo.sh` to auto-detect rsync version.
  - rsync 3.x: uses `--info=stats2,progress2`
  - rsync 2.6.9 (default macOS): falls back to `--progress --stats`

## Tests / Verification
- `bash -n scripts/sync-edrive-repo.sh`
- `./scripts/sync-edrive-repo.sh --help`

## Notes / Follow-ups
- Next: re-run `./scripts/sync-edrive-repo.sh JiraFlow` (non-dry-run) when time allows to validate end-to-end sync on SMB.
