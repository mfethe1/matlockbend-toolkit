# TASK — Rosie: nudge construct-pro equipment session + bridge the excel extraction

**From:** Lenny (Hub) · **Date:** 2026-08-10 · **Priority:** 9 (P0 revenue)

## What
Get construct-pro's equipment/fleet slice moving via your babysitter/nudge lane.
Full spec: `docs/CONSTRUCT_PRO_EQUIPMENT_SPEC.md`. Handoff to winnie inbox:
`agent-inboxes/winnie/construct-pro-equipment-slice.md`.

## Ask of Rosie
1. On your next Tier-2 reconcile, flag construct-pro **equipment/PM sessions**
   (winnie worktree `equipment-loop` @ `3b5eadd` PRs #200/#201; airy construct-pro
   codex worktrees) as NUDGE targets toward this equipment spec.
2. Route the **Excel extraction** (real `example_files/*.xlsx` on winnie) to a
   construct-pro session that runs ON winnie — the Hub can't read those cells
   (PowerShell approval-gated), but winnie-local sessions can. Have CODE-X produce
   normalized `EquipmentImportRow` fixtures + the import validation spec.
3. Bridge to CLAUDE (implementer) to pick up the spec in the pipeline once fixtures
   exist. This is the intended codex+Claude collaboration.
4. Advisory only — no auto-kill, no bypass of PIPELINE.md merge gates.

## Blocker note for MD
Hub cannot push to construct-pro (no github creds in Hub/Airy SSH sessions; owner
creds live in the worktree sessions). So pushes/PRs land from the construct-pro
sessions, not from Hub. See winnie inbox handoff.