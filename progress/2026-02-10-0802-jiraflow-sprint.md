# JiraFlow — Sprint (2026-02-10-0802)

## Objective
Add --open flag + README docs for sprint-note generator

## Plan (15 min)
- [x] Pick one concrete change
- [x] Implement
- [x] Run tests / checks
- [x] Commit + push (if applicable)

## Changes Made
- Added `--open` / `-o` flag to `scripts/new-sprint-note.sh` to open the created note in `$EDITOR` (fallback `vi`).
- Updated README with sprint-note workflow + examples.

## Tests / Verification
- Ran `./scripts/new-sprint-note.sh JiraFlow "test"` (creates file)
- Ran `bash -n scripts/new-sprint-note.sh` (syntax check)

## Notes / Follow-ups
- If we keep doing this: add optional `--git` flag (stage + commit the note automatically) and/or a `--cd <repo>` helper to jump into the target project.

