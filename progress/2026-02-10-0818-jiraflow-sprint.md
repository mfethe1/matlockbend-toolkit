# JiraFlow — Sprint (2026-02-10-0818)

## Objective
Add rsync helper to sync JiraFlow/FermWare/NexusOS repos off SMB for fast local dev

## Plan (15 min)
- [ ] Pick one concrete change
- [ ] Implement
- [ ] Run tests / checks
- [ ] Commit + push (if applicable)

## Changes Made
- Added `scripts/sync-edrive-repo.sh` to rsync JiraFlow/FermWare/NexusOS from `~/EDrive-mount/Projects/...` to `~/local-repos/...` for fast git/test iteration.
- Updated README with usage docs.

## Tests / Verification
- Ran `./scripts/sync-edrive-repo.sh --help` (prints usage correctly).

## Notes / Follow-ups
- Next: run a real sync for JiraFlow and confirm `git status` performance improvement + add recommended excludes once we see repo sizes.
