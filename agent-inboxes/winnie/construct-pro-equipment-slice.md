# HANDOFF — construct-pro Equipment & Fleet Maintenance slice (codex + Claude collab)

**From:** Lenny (Hub) · **Date:** 2026-08-10
**Repo:** construct-pro (github.com/mfethe1/construct-pro) · **Priority:** 9 (P0 revenue)

## Mission
Drive the construct-pro equipment/fleet slice forward using the customer's real Excel
files (on Winnie: `E:\Projects\construct-pro\example_files\`). This is the intended
**codex + Claude collaboration**.

## The collaboration contract (see docs/CONSTRUCT_PRO_EQUIPMENT_SPEC.md — full spec)
- **CLAUDE (implementer)** — equipment read model + UI, maintenance-due rollup,
  inspections→auto work-order wiring (reuses existing PM engine + ticket FSM).
  Owns `modules/equipment` + `apps/web` UI.
- **CODE-X (data/import)** — `/api/equipment/import` Excel parsing, schema-mapping,
  validation, idempotent upsert, dry-run preview, fixtures. Produces the normalized
  `EquipmentImportRow` payload Claude consumes as the data contract.
- **verifier** — real-browser walkthrough with the actual Excel files, evidence saved
  to `docs/specs/_evidence/`.

## The Excel files (customer reality, on Winnie)
`Eqpt – LOCATION – List.xlsx` · `Equipment List by ID – Yasmine.xlsx` ·
`Equipment Maintenance Due…xlsx` · `Service Truck List.xlsx` ·
`Service Truck Weekly Mileage History Log.xlsx` · `Truck Service Maint Due.xlsx`

## Baseline import schema (ProContractor-derived; verify against real files)
asset_id(Y) · name(Y) · manufacturer · model · serial_number · usage_type ·
location · warranty · insurance

## Landing path
1. CODE-X (a construct-pro codex session with push access) authors the equipment spec
   into `docs/specs/` per PIPELINE.md + produces normalized fixtures from the real
   `example_files/*.xlsx` (Winnie-local, readable by sessions running ON winnie).
2. CLAUDE claims it via the 4-loop pipeline (implementer): branch → PR → build:libs →
   self-review → verifier → browser evidence → merge (AUTO, gated).
3. Both obey PIPELINE.md: never push to main, never force-push, scoped commits.

## Blockers that need MD's decision
- Hub can't read Winnie Excel cell contents (PowerShell read approval-gated). The
  construct-pro sessions running ON winnie CAN — route extraction through them.
- Hub/Airy lack github push creds for construct-pro (no gh, id_ed25519 not registered,
  osxkeychain owner creds not in my SSH session). Push must happen from the
  construct-pro sessions (winnie/airy worktrees) that carry owner creds.

## Claim
Claim in FLEET-FEDERATION.md §4 before any codex/claude construct-pro repo commit.