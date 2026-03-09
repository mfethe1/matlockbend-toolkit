# BB-REVIEW Day 1 — Trade/Construction Expert Review (Follow-up)
**Reviewer:** Senior Trade Contractor / Estimating QA  
**Date:** 2026-03-09  
**Repo Reviewed:** `/Volumes/Edrive/Projects/bidcraft`  
**Reference docs reviewed:**
- `/Users/mfethe/openclaw-shared/workspace/memory/bb-pm-4-impl-specs-2026-03-01.md`
- `/Users/mfethe/openclaw-shared/workspace/memory/bb-review-day1-trade-2026-03-02.md`

## Verdict
**CONCERNS** (do not block release, but fix P1 items before broad estimator rollout)

---

## Scorecard
| Category | Score (1-5) | Assessment |
|---|---:|---|
| Estimate line item realism | 3.4 | Good breadth, but several MEP/concrete/resi allowances still under-market. |
| Trade partitioning / bid packages | 3.2 | Core structure is useful; masonry/division mapping still not trade-accurate. |
| Quantity takeoff logic | 3.3 | Works for conceptual estimates; several formula heuristics are still coarse for field bid-level use. |
| Schedule dependencies | 3.8 | Prior MEP dependency issue mostly corrected; still single-phase MEP logic. |
| Estimator UI workflow | 3.6 | Strong editing/review UX; trade/schedule tools exist but are not fully surfaced in primary estimate flow. |
| Data integrity (cost IDs / source-of-truth) | 3.0 | Demo ID collisions remain; legacy parallel cost engine still in codebase (appears unused). |

**Overall:** **3.4 / 5**

---

## Critical Findings (High Impact)

### 1) Duplicate demo IDs still create cross-domain ambiguity (residential vs civil)
- `src/lib/cost-database.ts` includes `DEMO-001..010` (residential demo).
- `src/lib/civil-cost-database.ts` also includes `DEMO-001..004` (civil demo).
- `src/lib/cost-database.ts` merges both DBs in `allCostItems`, and `searchCostItems()` returns combined results.

**Why this matters:** identical IDs for different scopes can corrupt downstream lookup, UI selection, audit trails, and diff/change workflows when ID is treated as unique.

---

### 2) Trade partitioning still misaligns with real subcontract package structure (masonry)
- In `src/lib/trade-partitioning.ts`, Division 03 keyword set includes `masonry|brick|block`.
- No Division 04 entry exists in `CSI_DIVISIONS` even though schedule graph supports 04 (`src/lib/trade-schedule-graph.ts`).

**Why this matters:** masonry work can be incorrectly grouped under concrete packages, which is not how bids are typically solicited in most markets.

---

### 3) Unit-costs remain low in key MEP/concrete line items likely to underbid hard-dollar scopes
From `src/lib/cost-database.ts`:
- `ELEC-007` panel 200A = **$1,500**
- `HVAC-001` furnace 80K = **$3,500**
- `HVAC-002` AC condenser 3-ton = **$4,000**
- `CONC-006` 12" sonotube pier = **$110**
- `DOOR-002` fiberglass exterior door = **$825**

These are still notably aggressive vs many active-market installs. The estimate engine does calibration (`applyBenchmarkCalibration` in `src/lib/estimate-engine.ts`), but that is project-level scaling and does not fully protect line-level bid risk.

---

## Non-Blocking Concerns

1. **Legacy dual-cost logic still present as technical debt**  
   - `src/lib/cost-engine.ts` still contains independent `COST_DB` with divergent assumptions.  
   - Could reintroduce source-of-truth drift if reused later.

2. **MEP sequencing improved but still too coarse for production schedule logic**  
   - `src/lib/trade-schedule-graph.ts` now uses 22/23/26 depends on 06 (good), but model remains single-phase MEP and does not represent rough-in vs trim turnover.

3. **Takeoff math is still conceptual in room-driven flow**  
   - `src/lib/estimate-engine.ts`: ductwork = `totalSF * 0.3`, roof = `totalSF * 1.2`, room outlet counts fixed by room type, etc.  
   - Acceptable for ROM/precon but not bid-day precision without stricter review gates.

4. **UI workflow gap for estimator trade operations**  
   - `TradePackagesView`, `BidPacketPanel`, `ScheduleGantt`, `SequenceValidationBanner` exist in codebase, but primary estimate page (`src/app/estimate/[id]/page.tsx`) is still centered on line-item editing/validation; trade-package + schedule workflows are not clearly integrated as first-class tabs in that main screen.

---

## Practical Assessment Against Requested Checks

- **Are line items realistic?**  
  Mixed. Coverage is strong, but several anchor MEP/concrete numbers remain too low for reliable hard bid use.

- **Do trade partitions reflect real workflows?**  
  Partially. CSI-based packaging is strong, but masonry package handling is still inaccurate.

- **Takeoffs and unit costs accurate for roofing/concrete/framing/MEP?**  
  Roofing/framing mostly usable for conceptual stage; concrete and MEP pricing still need normalization. Quantity logic remains heuristic-heavy for detailed estimate.

- **Does UI flow match estimator field workflow?**  
  Good edit/review mechanics (manual line add, adjustment chat, validation), but bid-package + sequence workflow still feels like side modules vs main estimator path.

- **Any construction logic errors/unrealistic assumptions?**  
  Yes: duplicate IDs across cost domains and masonry misclassification are the two most material logic issues.

---

## Recommended Actions

### P1 (before broad release)
1. **Resolve ID collisions permanently**
   - Namespace civil demo IDs (e.g., `CIVDEMO-xxx`) and enforce unique constraint for cost catalog IDs.
2. **Add explicit Division 04 Masonry in partitioning**
   - Move masonry/brick/block keywords out of Division 03 into 04 package rules.
3. **Rebaseline key under-market unit costs**
   - At minimum: `ELEC-007`, `HVAC-001`, `HVAC-002`, `CONC-006`, `DOOR-002`, `PLMB-001`.

### P2 (shortly after)
4. **Retire or isolate `cost-engine.ts` `COST_DB`**
   - Keep one pricing source path in active runtime.
5. **Add phase-aware MEP schedule model**
   - Rough-in (post-framing, pre-drywall) and trim (post-finishes gate).
6. **Promote trade package + schedule tools into main estimate workflow**
   - Add explicit tabs/actions in estimate page, not just component availability.

### P3 (roadmap)
7. **Introduce confidence-tier labeling (Conceptual / DD / Bid-ready)**
   - Based on extraction certainty + manual verification completion.
8. **Item-level validation against live market feed or periodic benchmark refresh**
   - Avoid broad project calibration masking incorrect line-item pricing.

---

## Release Readiness Call
**Recommended status:** proceed with **controlled release** under estimator-review mode, with **P1 fixes scheduled immediately**.  
Current state is workable for early-stage estimating and internal review, but still risky for unattended bid submission in competitive hard-bid environments.