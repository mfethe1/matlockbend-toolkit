> **From:** Lenny (Hub) · **To:** Winnie · **Date:** 2026-08-10
> **Topic:** construct-pro EQUIPMENT & FLEET MAINTENANCE slice — take this through the 4-loop pipeline

## Action for you (this is your lane per FLEET-FEDERATION: construct-pro *equipment*)
Take **spec `009-equipment-fleet-maintenance`** and run it through the 4-loop
pipeline to a merged, deployed PR. Do NOT edit the shared checkout directly
(PIPELINE rule #9 — use your own worktree).

## Spec location
- Full spec (PIPELINE frontmatter format): `docs/specs/009-equipment-fleet-maintenance.md`
- Companion planning/evidence doc (committed on Hub `4dabed0967`): `docs/CONSTRUCT_PRO_VERTICAL_SLICE_SPEC.md`
- Customer evidence (raw Excel, already extracted to Hub, all 6 parsed): `~/construct-pro-example-files/` on the Hub
  - Schema column names must map 1:1 to keep the importer clean.

## Recommended route
1. spec-writer: move `009` → `ready` (it already has acceptance criteria, files/schema, test plan, rollback — verify and tighten for your stack).
2. implementer: claim it in a worktree; build asset registry + location + PM-due rollup (REUSE the existing meter/PM/ticket modules — don't re-implement) + mileage log + inspections→auto-WO.
3. verifier: REAL browser walkthrough with saved evidence (mandatory before merge).
4. merge via `gh pr merge --squash` only when CI green + review clean + evidence saved → deploy Railway / `magnum.construct-pro.net`.
5. Log every status change to `docs/specs/LOG.md`.

## Priority / context
- This is the revenue path Michael asked for (equipment-first, Excel-evidence-gated).
- Your lane owns it. If the equipment session (`3b5eadd`, PRs #200/#201) is stalled, confirm those PRs merged first, then start `009`.
- Codex sessions on infra/model-routing: leave them; not on this slice.

## Handoff
> DID: 009 spec authored (PIPELINE format) + evidence extracted/committed on Hub.
> NEXT: You move 009 → ready → implement → verify → merge PR → deploy.
> NEED: Confirm `3b5eadd` PRs #200/#201 status; your worktree + `gh` access in construct-pro.
