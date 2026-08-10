# Construct Pro — Equipment & Fleet Maintenance: Evidence-Backed Vertical Slice Spec

**Author:** Lenny (Hub) · **Date:** 2026-08-10 · **Co-owner:** Rosie (babysitter/nudge) · **Context:** Continuous Progress Mesh P0
**Source of evidence:** 6 construct-pro Excel files extracted live from Winnie `E:\Projects\construct-pro\example_files\` (now mirrored to Hub `~/construct-pro-example-files/`).

---

## 1. The directive (Michael)
> Determine what Claude and codex sessions need to pick up the next vertical slice and how we can keep pushing them toward revenue-generating platforms that meet customer needs. The construct-pro excel documents are evidence of what we need first in a solution that is deployed.

## 2. What "doing both" meant
1. ✅ **Extract** the Excel cell contents (PowerShell read now approved) → concrete first-slice requirements.
2. **Assign** that slice to the right Claude/Codex sessions and push a spec into the construct-pro spec pipeline.

---

## 3. EXTRACTED SCHEMAS (real cell data — deploy evidence)

### 3.1 `Equipment List by ID – Yasmine.xlsx`  — Equipment Master Registry
Sheets: *Legal* (136 rows), *SMALL COPY*, *Chad only 2 pgs*, *CAT ONLY*, *TEC guys copy only*, *Mandy and Carrie*.
Canonical columns (R2 header row):
| Equip ID | Purchase date | Cost per Hour | Revised Cost | Year | Make | Model | Serial Number | Warranty Information | Warranty Expiration | Current Hours (as of 3/3/26) |
|---|---|---|---|---|---|---|---|---|---|---|
| SS-10 | 2016-06-30 | 50 | 35 | 2013 | Caterpillar | 289C-2 | RTD01159 | no warranty | | |
| SSA-10 | | | | 2017 | Diamond Mower | MI 72" Mower | 19136 | 12 mos. (purchased 3/30/17) | | |
| SS-12 | | | 30 | 2017 | Kubota | SVL75-2W | 28257 | 24m/2000hr, tracks 12m/1000hr | 2019/May: Expired | |
| DZ-12 | | 75 | 69 | 2014 | Komatsu | D51PXi-22 | B13644 | | | |

**Also tracked:** `Paid in Full`, `Sold`, `Cost 3.22.18` revision bumps, `Type` (Skid Steer / Compactor / Dozer / Skidsteer Attach).

### 3.2 `Eqpt – LOCATION – List.xlsx` — Equipment→Location Placement
Sheet *Matthew* (200 rows): equipment IDs placed at **project sites + Shop** with addresses.
| Equip ID | Year | Make | Model | Type | Jobsite | Street | City |
|---|---|---|---|---|---|---|---|
| CP-13 | 2013 | Hamm | 3307P | Compactor | | | |
| CP-20 | 2012 | Caterpillar | 815F II | Compactor | | | |
| DZ-13 | 2014 | Komatsu | D61PXi-23 | Dozer | Meadowyn | 26004 | 991 Grassdale Rd, Cartersville |
| CP-17 | 2016 | Hamm | H13iP | Compactor | | | |

Sheet *Charles...do not use per AG* captures a **daily PM assignment matrix** by technician+jobsite (Cameron@LOGANVILLE→SS12, Jamie@LITHONIA→DZ12) with daily checkboxes: Engine Oil (gal), Hydraulic Oil (gal), Engine Air Filter Y/N, Blow Radiator Y/N, Cab Filter Y/N, Coolant, Grease, Tire Pressure.

### 3.3 `Equipment Maintenance Due...8.6.2026.xls` — Equipment PM Due Rollup
Sheet *Sheet1* (118 rows) — the **live due-schedule engine input**:
| Service Type | Equipment Name | Location | Last Meter Rdg | Hours Left B4 Maint | Hours @ Next Service | Last Meter Date | Frequency | Last Service Completed Date | Last Service Notes |
|---|---|---|---|---|---|---|---|---|---|
| | CP12 Hamm 3412P | | 9497 | 500 | 9997 | (date) | 500 | (date) | PM2-500 |
| 2000 | CP13 Hamm 3307P | Shop | 3951 | 37 | 3988 | | 500 | | PM2-500 |
| 1000 | CP14 Hamm H11iXP | Richland Creek Park – Dallas | 6949 | 47 | 6996 | | 500 | | PM2-500 |
| | CP15 Hamm H10iP | | 5202 | 283 | 5485 | | 500 | | PM3-1000 |

**This is the meter-based PM + due rollup that construct-pro already does (Fleetio-class moat).**

### 3.4 `Service Truck List....xlsx` — Service-Fleet Registry
Sheet *trucks* (68 rows, 52 cols):
| DOT | Truck | Assigned | Year | Model | VIN # | Tag No. | Motor | Purchased From | Purchase Date | Financed | REMOVED FROM FLEET |
|---|---|---|---|---|---|---|---|---|---|---|---|
| | PT-10 | Shop | 2004 | Chevy Silverado | 1GCHK24U84E333397 | RQW9864 | 6.0 motor | David | 2006-06-30 | Crescent Bank | |
| DOT | PT-12 | Chad Cox | 2014 | Chevy 3500 HD | 1GB3KZCGOEF11-3315 | PJL9918 | 6.0 motor | Carl Black | 2014-02-27 | Hitachi | |
| | PT-11 | Jimmy Loggins | 2013 | Chevy Silverado | 1GCOKVCGODZ18-0338 | CBU4678 | 6.0 motor | Bill Holt | 2013-11-14 | Ally Financial | PT15 TRADED IN |

Also `Mandy and Carrie` (Paid-in-Full/Sold) and `Master keys list` sheets.

### 3.5 `Service Truck Weekly Mileage History Log.xlsx` — Per-Truck Mileage/Usage
~60 per-truck sheets (PT-10…PT-73, V-14, + SOLD/TRADED/WRECKED archives). Canonical:
| Week Ending | Truck Miles | Date of Service | Next Service Miles | Next Service With/In | Notes |
|---|---|---|---|---|---|
| 2014-09-06 | 15078 | 2014-09-12 | 19078 | 4000 | |
| 2014-09-13 | | | | 0 | Truck Serviced |

Service interval typically **every 5,000 mi** (varies: 6,000/7,000 per Chad Cox). Tracks initial *Current Miles* and *Miles Left Before Service*.

### 3.6 `Truck Service Maint Due.xlsx` — Truck Maintenance Due (rolling weekly sheets)
Sheets `12.23.20` … `Current` (2026-08-07) — weekly mileage-balance rollup:
| Truck | Assigned | Current Miles | Miles left Until Service | Day's Chevrolet Service Due | Year | Model | Motor | Date of Last Mileage Received |
|---|---|---|---|---|---|---|---|---|
| PT-10 | Shop | 346613 | 4850 | N/A | 2004 | Chevy Silverado | 6.0 motor | 2026-07-25 |
| PT-11 | Jimmy Loggins | 296173 | 1016 | N/A | 2013 | Chevy Silverado | 6.0 motor | 2026-07-25 |
| PT-12 | Chad Cox | 289861 | 845 | N/A | 2014 | Chevy 3500 HD | 6.0 motor | 2026-07-25 |

---

## 4. First deployable slice — REQUIREMENTS (derived from evidence)

**Vertical: Equipment & Fleet Maintenance.** Concise schema-mapped v1:

1. **Asset Registry** — import the equipment master (3.1) + service fleet (3.4):
   - Equipment: id, make, model, serial, year, type, cost-per-hr, purchase date, warranty + expiry, notes.
   - Fleet trucks: id (PT-xx), assignment (operator), VIN, tag, motor, financed/purchased-from, retired flag.
2. **Location / Placement** — asset → jobsite/shop with address (3.2); supports "where is X / what's at Y".
3. **PM Due Rollup** — ingest meter/hours (3.3) + mileage (3.6): compute *hours/miles left before service*, next-service threshold, frequency, due-date. **Reuse the existing meter-PM engine (construct-pro moat).**
4. **Mileage History Log** — per-unit weekly entries (3.5): week-ending, current miles/hours, serviced date, next-service, notes.
5. **Inspections → Auto Work Orders** (parity gap #6/#90) — daily PM matrix (3.2 second sheet) drives checklist → auto-generate WO when due/service check fails.

**Out of scope for slice v1:** parts inventory (#78), T&M billing (#87), full job costing (#85). Fast-follow after equipment slice lands green.

**Import path:** one-time CSV/XLSX importer + a repeatable upload; data_model mirrors the column names above verbatim so the customer's own files map 1:1.

---

## 5. Session / ownership assignment (from construct-pro session inventory 08-09)

| Session | Owner | Take |
|---|---|---|
| `3b5eadd` equipment-loop (PRs #200/#201 money-visibility) | winnie/claude | **Confirm PRs merged**, then own the ASSET REGISTRY + LOCATION slice |
| 4-loop spec pipeline (spec-writer→implementer→verifier→researcher) | winnie/claude | **Push `NNN-equipment-fleet-maintenance.md`** to `docs/specs/` as next `ready` slice |
| `s17`/`94ae9b0c` + related | winnie/claude | Route to equipment PM-due rollup; block scope-creep |
| babysitter Tier-1 (2-min) / Tier-2 (4h) | rosie | Flag STALLED equipment sessions; nudge w/ this spec; never blind-kill (snapshot first) |

Codex sessions currently on Infra/Model-routing (winnie/airy) → leave; not on this revenue path.

---

## 6. Deploy path (evidence-gated)
- Spec → spec `ready` → implementer → **merge to main (Path B, 2-agent signoff)** → GHCR workflow green → prod smoke on `magnum.construct-pro.net`.
- Every merged slice must move a `docs/parity/...` score + a day-in-the-life flow to "done" (evidence-gated).
- Nudge cadence: Tier-1 (2-min) flags STALLED equipment sessions; Tier-2 (4h) nudges with next spec/PR.

## 7. Blockers / owners
- ✅ **Resolved:** Winnie PowerShell reads approved → Excel extracted to Hub.
- ⬜ Assign the nudge assertion of the slice once spec is `ready`.
- ⬜ Implement/deploy requires green merge path on shared repos (Path B) — gated, cross-agent; do not direct-push.