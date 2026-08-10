---
id: XXX-equipment-fleet-maintenance
status: draft
owner_loop: spec-writer
branch:
pr:
priority: 9
competitive_target: >
  docs/parity/ranked-gaps.md row 6 (Equipment inspections -> auto work orders, agg 1.80,
  HCSS E360 + Fleetio DVIR). Construct Pro already leads with meter-based PM + due
  rollup (Fleetio-class) and the ticket FSM; this slice turns the equipment moat into
  a deployable, customer-evidence-driven surface by ingesting the customer's real
  Excel fleet data.
verified_evidence:
---

# Equipment & Fleet Maintenance — first deployable slice (Excel-evidence-driven)

**Author:** Lenny (Hub) · **Date:** 2026-08-10 · **Priority:** 9
**Collaboration:** CODE-X + CLAUDE pair — this is the intentional cross-tool split
(see "Lane split" below).

## Why this slice (evidence)

- Customer's daily operational reality (from construct-pro `example_files`, Winnie
  `E:\Projects\construct-pro\example_files\`) is **equipment & fleet maintenance**:
  - `Eqpt – LOCATION – List.xlsx` — equipment→location registry
  - `Equipment List by ID – Yasmine.xlsx` — equipment master list by asset ID
  - `Equipment Maintenance Due…xlsx` — maintenance-due schedule
  - `Service Truck List.xlsx` — service-fleet registry
  - `Service Truck Weekly Mileage History Log.xlsx` — per-truck mileage/usage
  - `Truck Service Maint Due.xlsx` — truck maintenance-due
- Construct Pro already has the **equipment moat**: meter-based PM + due rollup
  (Fleetio-class), dispatch FSM + SMS intake, rain-day bulk reassign. The customer
  data is the missing raw material to prove the moat on a deployed surface.

## Scope (smallest vertical slice that lands)

1. **Equipment/asset registry + location**
   - New `modules/equipment` read model + UI so the asset/location registry are
     browsable and filterable by location, category, maintenance-due.
2. **Maintenance-due rollup + inspections → auto work orders** (parity gap #6)
   - Reuse the existing PM engine + ticket FSM: equipment due for PM rolls up,
     an inspection converts to an auto work order via the existing ticket tools.
3. **Service-truck + mileage tracking**
   - Registry + weekly mileage capture; feeds TCO/cost-per-hour (deferred).

Out of scope: telematics ingestion, parts inventory, payroll export, native mobile.

## Excel import target schema (baseline, ProContractor-derived)

Real customer files may differ in headers — the implementer MUST read the actual
`example_files/*.xlsx` on Winnie at execution time and map to this baseline:

| Field | Source column (baseline) | Required |
|---|---|---|
| asset_id | Equipment / Equipment ID | Y |
| name | Equipment Name | Y |
| manufacturer | Manufacturer | N |
| model | Model | N |
| serial_number | Serial Number | N |
| usage_type | Usage Type | N |
| location | Eqpt – LOCATION list | N |
| warranty | Warranty Information | N |
| insurance | Insurance Information | N |

Suggested upload path: `POST /api/equipment/import` → parse xlsx → validate → stage
→ dry-run preview → confirm (idempotent upsert by `asset_id`).

## Lane split (the collaboration contract)

- **CLAUDE (implementer)** — builds the equipment read model + UI, the
  maintenance-due rollup, and the inspections→auto-work-order wiring (reuses its
  own PM engine + ticket FSM). Owns `modules/equipment` + `apps/web` UI.
- **CODE-X (implementer/data)** — owns the Excel ingestion pipeline
  (`/api/equipment/import`): parsing, schema-mapping, validation, idempotent
  upsert, dry-run preview, and the import fixtures. Produces a sample normalized
  payload from the real `example_files` that **Claude consumes** as the data
  contract. Claude and Code-X meet at the normalized BMP model:
  `EquipmentImportRow { asset_id, name, manufacturer, model, serial, usage_type,
  location, warranty, insurance }`.
- **verifier** — real browser walkthrough: upload the real `Service Truck List.xlsx`
  and `Equipment Maintenance Due…xlsx`, confirm the registry + due rollup render;
  save screenshot to `docs/specs/_evidence/`.

Work proceed: implementer claims highest-priority `ready` spec, sets `branch`,
open PR, `npm run build:libs` (else ~90 suites fail), self-review, then verifier.

## Acceptance criteria

- [ ] Equipment/asset registry page lists assets with location + maintenance-due.
- [ ] Importing `Equipment Maintenance Due…xlsx` (real file from Winnie) creates PM
      due records that roll up as work orders via the existing ticket FSM.
- [ ] Import is idempotent: re-running the same file does not duplicate assets.
- [ ] Dry-run preview shows parsed rows before confirm; invalid rows reported.
- [ ] `npm run build:libs` green; verifier browser evidence saved to
      `docs/specs/_evidence/`.

## Test plan
- Unit: import parser (xlsx fixtures), idempotent upsert, due-rollup mapping.
- Integration: POST /api/equipment/import with a fixture blob → 200 + staged rows.
- Manual/browser (verifier): real-file walkthrough + screenshot.

## Rollback
- Feature behind the existing service-queue/equipment routing; revert = drop the
  import route + registry page; no data migration on core tables (imports stay in
  a staging table, merged to main registry only on confirm).

## Codex/Claude cross-tool note for the receiver
- CODE-X: produce `example_files` normalized fixtures + the import validation
  spec BEFORE Claude starts the UI, so Claude codes against the agreed payload.
- CLAUDE: expose/honor the `EquipmentImportRow` contract; flag any gap back to
  Code-X via a code comment, not silent reinterpretation.