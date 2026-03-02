# BB-REVIEW Day 1 — Trade/Construction Expert Review
**Reviewer:** Jake Moretti (Senior Trade Contractor, 25yr)
**Date:** 2026-03-02
**Verdict:** CONCERNS

## Scorecard
| Category | Score (1-5) | Notes |
|----------|------------|-------|
| Unit Cost Accuracy | 3 | Most residential items within range; civil DB strong. Several items >30% off RS Means. |
| Trade Partitioning Logic | 4 | Solid CSI keyword matching with multi-hit scoring. A few misclassification risks. |
| Labor/Material Splits | 4 | Division-level heuristics are reasonable. Could be tighter at item level. |
| Bid Package Workflow | 4 | Reflects real GC workflow well. Missing invitation letter / bid form templates. |
| Schedule Dependencies | 3 | Good CPM implementation. MEP sequencing oversimplified — no rough-in vs. trim phases. |
| Quantity Takeoff Units | 4 | Units are correct across the board. Asphalt in SY (civil) vs SF (residential) is internally inconsistent. |
| Missing Critical Items | 3 | No fire suppression, no elevator/conveying, no structural steel detail, no waterproofing membranes for commercial. |
| UI/UX for Estimators | 4 | Chat panel with NL commands is genuinely useful. Needs CSV import and manual line item add. |

**Overall: 3.6 / 5**

## Critical Findings

### 1. Cost Engine Uses a Separate Hardcoded DB (`cost-engine.ts` COST_DB) That Conflicts With Main DB
The `cost-engine.ts` has its own `COST_DB` with ~30 items at different price points than `cost-database.ts`. For example:
- `COST_DB["windows_standard"]` = **$450/EA** vs `WIN-001` in main DB = **$400/EA** (vinyl double-hung)
- `COST_DB["ext_door_entry"]` = **$1,200/EA** vs `DOOR-002` (fiberglass) = **$825/EA** — **45% higher**
- `COST_DB["drywall"]` = **$2.50/SF** (hung+taped+finished combined) vs main DB `DRY-001` ($1.25 hung) + `DRY-004` ($1.25 tape/finish) = **$2.50 total** — actually consistent but confusing to maintain two sources of truth
- `COST_DB["ext_door_sliding"]` = **$1,800/EA** vs `WIN-003` (vinyl sliding patio) = **$1,000/EA** — **80% higher**
- `COST_DB["bathroom_full"]` = **$8,000/EA** lump sum — this is a dangerous shortcut; real estimators price fixtures individually

**Impact:** Two divergent cost databases means the estimate output depends on which code path runs. This is a data integrity issue that will confuse users and produce inconsistent bids.

### 2. MEP Schedule Dependencies Don't Reflect Rough-In vs. Trim Phases
`trade-schedule-graph.ts` has Divisions 22/23/26 (Plumbing/HVAC/Electrical) all depending only on Division 03 (Concrete). In reality:
- MEP rough-in happens **after framing (06)** and **before drywall (09)**
- MEP trim/finish happens **after drywall/paint (09)**
- Current graph allows MEP to start right after concrete, which could schedule rough-in before framing exists

The dependency `"22": ["03"], "23": ["03"], "26": ["03"]` should be `"22": ["06"], "23": ["06"], "26": ["06"]` for rough-in phase.

### 3. Several Unit Costs >30% Off RS Means (2025-2026)

| Item ID | Description | BuildBid Cost | RS Means ~Range | Delta |
|---------|-------------|--------------|----------------|-------|
| ELEC-007 | 200A breaker panel | $1,500 EA | $2,000-$2,500 | **~35% low** |
| HVAC-001 | Gas furnace 80K BTU 95%+ | $3,500 EA | $4,500-$5,500 | **~30% low** |
| HVAC-002 | AC condenser 3-ton | $4,000 EA | $4,800-$6,000 | **~25% low** |
| CONC-006 | 12" sonotube pier | $110 EA | $150-$180 | **~35% low** |
| MISC-003 | PT wood deck | $25/SF | $30-$38/SF | **~25% low** |
| DOOR-002 | Fiberglass exterior door | $825 EA | $1,100-$1,400 | **~35% low** |
| PLMB-001 | 50-gal gas water heater | $1,200 EA | $1,500-$1,800 | **~25% low** |
| WTR-005 | Fire hydrant assembly (civil) | $6,000 EA | $5,500-$7,000 | OK |
| EROS-002 | Construction entrance 50' | $5,000 EA | $3,000-$4,500 | **~30% high** |

The residential MEP equipment (panels, furnaces, condensers) consistently runs low. This will produce bids that are under-market and could burn a GC on a hard-bid job.

## Concerns (non-blocking)

### 4. Masonry Lumped Into Division 03 (Concrete)
The trade-partitioning keywords for Division 03 include `/\bmasonry\b/i, /\bbrick\b/i, /\bblock\b/i`. Masonry is CSI Division **04**. While Division 04 exists in the schedule graph (`DIVISION_DEPENDENCIES`), there's no Division 04 entry in `CSI_DIVISIONS` in `trade-partitioning.ts`. Brick veneer (`EXT-004`, `EXT-005`) would route to Division 03 (Concrete) instead of a dedicated masonry package. Most GCs solicit masonry as a separate trade.

### 5. Housewrap/Exterior Finish Classification Ambiguity
`EXT-001` (Tyvek housewrap) contains "exterior" which could match Division 07 (keyword `/\bexterior\s*finish\b/i`) or Division 32 (keyword — no match). Currently it would hit Division 07 via `/\bsealant\b/i` or possibly Division 06 via no match — actually it would likely go **unclassified** since "housewrap" doesn't match any keyword. Should add `/\bhousewrap\b/i` or `/\bweather\s*barrier\b/i` to Division 07.

### 6. Self-Perform Threshold Inconsistency
`trade-partitioning.ts` uses $20,000 threshold; `trade-package-assembler.ts` defaults to $5,000. The assembler's value wins since it's downstream, but the partitioning engine also flags self-perform packages at $20K that get overridden. Should be a single configurable constant.

### 7. Asphalt Unit Inconsistency
Residential DB: `MISC-001` asphalt driveway = **$7.00/SF**
Civil DB: `CIVASP-002` 4" asphalt = **$36.00/SY** = $4.00/SF
These describe similar work at very different price points. The residential number is actually more realistic for a thin residential driveway; the civil number is for full-depth road section. But an estimator switching between project types will get confused.

### 8. No Add-Alternates or VE (Value Engineering) Workflow
Real estimating involves base bid + alternates. The current system is flat — one estimate, one total. GCs routinely need to present "Base Bid: $X, Alt 1 (upgrade to standing seam): +$Y". This is a product gap, not a code bug.

### 9. Cost Engine Quantity Takeoff Is Very Rough
`cost-engine.ts` uses `Math.sqrt(totalSqft / stories) * 4` for perimeter and `rooms.length * 20` for interior wall LF. These are napkin-math heuristics acceptable for a conceptual estimate but will be 20-40% off on real projects. The engine should flag these as "conceptual" confidence level.

### 10. Civil Demo IDs Collide With Residential Demo IDs
Both databases have `DEMO-001`, `DEMO-002`, etc. with completely different items (residential: "Demo drywall" vs civil: "Pavement removal, asphalt"). The `searchCostItems()` function merges both databases — a search for demo items will return mixed results with duplicate IDs. This will cause bugs in any lookup-by-ID logic.

## Strengths

1. **Comprehensive residential cost database** — 150+ items covering all major trades from sitework through final clean. Good coverage of accessories (drip edge, J-channel, etc.) that junior estimators often miss.

2. **Civil/utility database is professional-grade** — Storm sewer pipe sizing from 15" through 48" RCP, sanitary manholes by depth range, water main from 6" through 16" DIP. This is the level of detail real civil estimators need. Erosion control items (SWPPP, sediment basins, construction entrances) show someone knows DOT work.

3. **Regional multipliers are realistic** — NY at 1.42, SF at 1.38, Rural South at 0.82. These track RS Means city cost indices well.

4. **Trade partitioning uses multi-hit keyword scoring** — `classifyLineItem()` counts keyword matches per division and picks the highest. This is smarter than first-match and reduces misclassification. Good engineering decision.

5. **CPM schedule graph with forward/backward pass** — Proper critical path calculation with float computation. Topological sort handles the DAG correctly. This is textbook CPM done right.

6. **Chat panel NL commands** — The `parseCommand()` function handles "reduce X by Y%", "set X quantity to N", "swap X for Y", "remove X" — these are exactly the adjustments estimators make during bid day. The "Apply All" batch feature is smart.

7. **Labor/material split heuristics by division** — Division 09 (Finishes) at 55% labor, Division 08 (Openings) at 30% labor, Division 44 (Testing) at 80% labor — these are all in the right ballpark per RS Means crew composition data.

8. **Self-perform detection** — Auto-flagging small packages as GC self-perform candidates mirrors real bid strategy. Most GCs self-perform general conditions, small demo, and cleanup.

## Recommendations

### Priority 1 (Do Before Launch)
1. **Eliminate dual cost databases.** `cost-engine.ts` COST_DB must go. Route all pricing through `cost-database.ts` + `civil-cost-database.ts`. One source of truth.
2. **Fix Demo ID collisions.** Prefix civil demo items as `CIVDEMO-001` etc., or use a namespace.
3. **Update MEP schedule dependencies** to depend on Division 06 (Framing) not Division 03 (Concrete) for rough-in.
4. **Adjust flagged unit costs** — especially ELEC-007 ($1,500→$2,200), HVAC-001 ($3,500→$4,800), DOOR-002 ($825→$1,100), CONC-006 ($110→$160).

### Priority 2 (Soon After Launch)
5. **Add Division 04 (Masonry)** to `CSI_DIVISIONS` in trade-partitioning with appropriate keywords. Move brick/block/masonry items out of Division 03.
6. **Add housewrap/weather barrier keywords** to Division 07.
7. **Unify self-perform threshold** to a single config constant.
8. **Add item-level labor/material splits** from the `costDatabase` (which already has `materialCost`/`laborCost` fields) instead of only using division-level percentages.

### Priority 3 (Roadmap)
9. **Add-alternates / VE workflow** — let users create alternate line item groups.
10. **CSV/Excel import** for the chat panel — estimators will want to paste from their own spreadsheets.
11. **Bid invitation template generation** — the packets are assembled but there's no cover letter, bid form, or RFI response template.
12. **Phase-based MEP scheduling** — split MEP into rough-in and trim phases with drywall as the gate between them.
13. **Fire suppression (Division 21)** — completely missing from cost databases. Required on most commercial and many residential (3+ stories).
