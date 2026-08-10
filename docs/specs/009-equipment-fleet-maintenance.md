---
id: 009-equipment-fleet-maintenance
status: draft
owner_loop: spec-writer
branch:
pr:
priority: 10
competitive_target: >
  Beats docs/parity/ranked-gaps.md gap #6/#90 "Equipment inspections → auto work
  orders" (Fleetio-class equip/PM moat). Evidence: the construct-pro customer's own
  Excel files (equipment master, location list, maintenance-due rollup, service-truck
  fleet + mileage). A deployed solution must handle this vertical before any that
  assume it.
verified_evidence:
---

# 009 — Equipment & Fleet Maintenance (asset registry, location, PM-due, mileage)

## Why this slice (evidence, not inferred)
The construct-pro customer's daily reality is **equipment & fleet maintenance**. Six
customer Excel files (extracted live from Winnie `E:\Projects\construct-pro\example_files\`,
mirrored on Hub `~/construct-pro-example-files/`) prove the required data model:

| Source file | Schema columns |
|---|---|
| `Equipment List by ID – Yasmine.xlsx` | Equip ID, purchase date, cost/hr, revised cost, year/make/model, serial, warranty info/expiry, current hours, paid-in-full, sold |
| `Eqpt – LOCATION – List.xlsx` ("Matthew") | Equip ID → jobsite/shop + street/city; plus technician×site PM matrix (oil, hyd, air filter, radiator, cab filter, coolant, grease, tire pressure) |
| `Equipment Maintenance Due...8.6.2026.xls` | Service Type, Equipment Name, Location, Last Meter Rdg, **Hours/Miles Left B4 Maint**, Hours@Next Service, Last Meter Date, Frequency, Last Service Date, Notes |
| `Service Truck List....xlsx` | PT-xx, operator, year/model, VIN, tag, motor, purchased-from/date, financed, retired flag |
| `Service Truck Weekly Mileage History Log.xlsx` | ~60 per-truck sheets: Week Ending, Truck Miles, Date of Service, Next Service Miles, Next Service With/In, Notes |
| `Truck Service Maint Due.xlsx` ("Current") | Truck, Assigned, Current Miles, **Miles left Until Service**, Service Due, last mileage received (to 2026-08-07) |

## Acceptance criteria
1. **Asset Registry** — import equipment master + service fleet; CRUD on: id, make,
   model, serial, year, type, cost-per-hr, purchase date, warranty + expiry, notes;
   fleet: operator, VIN, tag, motor, financed, retired flag.
2. **Location / Placement** — asset → jobsite/shop with address; query "where is X",
   "what's at Y".
3. **PM Due Rollup** — ingest meter/hours + mileage: compute hours/miles-left-before-service,
   next-service threshold, frequency, due date. **Reuse the existing meter-PM engine.**
4. **Mileage History Log** — per-unit weekly entries: week-ending, current miles/hours,
   serviced date, next-service, notes.
5. **Inspections → Auto Work Orders** — daily PM matrix drives checklist; auto-generate
   WO when due or check fails (parity gap #6/#90).
6. **Data model mirrors the Excel column names verbatim** so the customer's files map 1:1.

## Exact files / schema touched
- New importer: once-off XLSX/CSV import for the six files above.
- DB tables mirroring the columns in section "Why this slice".
- Reuse existing `meter`/`PM`/`ticket`/`work-order` modules (construct-pro moat) — do NOT
  re-implement; extend.
- Data model + API + one admin screen per criteria (asset, location, due rollup, mileage).

## Out of scope (v1)
Parts inventory (#78), T&M billing (#87), full job costing (#85) — fast-follow after this lands green.

## Test plan
- Import each of the six real Excel files without error; column counts match.
- PM-due math: known fixture (e.g. CP14: meter 6949, freq 500 → next 6996, left 47) verifies.
- Inspections → auto-WO triggers on due.

## Rollback note
Feature-flagged; drop tables/columns in one migration revert. No destructive backfill.

## Ownership
Owner: Winnie (construct-pro equipment lane, per FLEET-FEDERATION). Route through
4-loop pipeline: spec → ready → implementer (worktree) → PR → verifier (browser
evidence) → merge. Companion planning doc: `docs/CONSTRUCT_PRO_VERTICAL_SLICE_SPEC.md`
(committed on Hub `4dabed0967`).
