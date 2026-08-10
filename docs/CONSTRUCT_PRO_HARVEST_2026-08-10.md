# Construct-pro Codex/Airy Harvest — what to pick up (2026-08-10)

**Author:** Lenny (Hub) · **Method:** `gh pr list` + worktree status across Airy
codex sessions + construct-pro PR review. Read-only harvest; no sessions killed.

## 1. The critical overlap — PR #210 vs my #208 (ALIGN, don't duplicate)
- **PR #210** `integrate/equipment-loop` (base=main, author mfethe1, opened 08-10):
  lands the **equipment fleet-export loop** from `worktree-equipment-loop` (12 commits,
  never merged). Ships:
  - **`packages/core-platform/src/workbook/writer.ts`** — a real **streaming `.xlsx`
    writer** (confirmed present in #210 diff)
  - nightly + on-demand fleet **exports** (worker entry, FSM)
  - **data-class gating** so exports never carry financials unless granted
  - rate limiting + failure alerting
  - `docs/equipment-intake/` (BACKLOG, FILE-MAP, LEDGER, README) — ingestion intent
  - fleet-pm UI: FleetPmScreen, RequestFleetExportButton, FinancialAccessPanel
- **My PR #208** `lenny/equipment-fleet-spec-012` (base=main): the **import** side —
  `POST /api/equipment/import` parsing customer Excel → existing schema, plus registry
  UI + maintenance-due rollup + inspections→auto work orders. **No xlsx writer/reader
  overlap** — #210 is export, #208 is import.

**Action:** #208 MUST reference/build on #210's `workbook/writer.ts` (share the xlsx
utility; import is the parse mirror). Put #210 in #208's "foundation" note. If #210
isn't merged yet, slate #208 to sit on top of it in the stack (or rebase onto it once
merged). **Do not build a second xlsx path.**

---

## ⚠️ CORRECTION (2026-08-10, checked against network truth on Airy+Winnie)
The equipment slice is FAR more mature than the #210/#208 view alone. **Headless codex
has already built most of the parity-gap #6 surface — as un-PR'd branches.** These were
missed by my initial harvest (which only checked OPEN PRs); verify against these, do
NOT rebuild:

| Branch (origin) | Content (vs main) | PR status |
|---|---|---|
| `codex/issue-90-equipment-inspections` | **3,370 insertions** — versioned inspections, **atomic failed-item work orders**, role-aware write gate, 869-line migration (`20260803060000_equipment_inspections.sql`), `modules/equipment/src/services/inspections.ts` (231+) | **NO open PR** (branch-only) |
| `feat/equipment-repair-resale-surface` | **4,956 insertions** — decision-desk service (542 lines), repair/resale surface, 418-line `0038_equipment_decision_desk.sql` migration | **NO open PR** |
| `codex/equipment-warranty-compliance` | security: close role-blind write path | **#124 OPEN** |
| `integrate/equipment-loop` (#210) | export + xlsx writer | #210 OPEN (verify-blocked) |
| `worktree-equipment-loop` | source for #210 | merged-in intent |

**Consequence for #208:** its "inspections → auto work orders" and "equipment
registry/repair surface" sub-items are likely ALREADY BUILT by these branches. #208
should become a **coordination/manifest slice** that (a) lands the un-PR'd codex work
as proper stacked PRs, (b) adds only the genuinely-missing import pipeline + the
customer-Excel ingestion evidence. Do not re-spec what `issue-90` and
`repair-resale-surface` already deliver.

**Winnie Excel files (the management-task data, confirmed present):**
`Eqpt - LOCATION - List.xlsx` · `Equipment List by ID- Yasmine.xlsx` ·
`Equipment Maintenance Due...8.6.2026.xls` (**legacy .xls**) · `Service Truck List....xlsx` ·
`Service Truck Weekly Mileage History Log.xlsx` · `Truck Service Maint Due.xlsx` · plus `notes/`.
Import parser must handle BOTH .xlsx and legacy .xls.

## 2. Health of the construct-pro open-PR set (19 open)
- **Orphaned stack — FIX:** **PR #67** `codex/sms-service-request-runtime` has
  base=`codex/competitive-eval-harness-clean` which has **NO open PR** (branch exists
  on origin d28a6f5c, but nothing targets it). #67 can't reach main. Fix: open the
  missing base PR, or cherry-pick #67 onto a main-fresh branch (stacked-PR pitfall).
- **Stacked (valid):** #67's chain is the only non-main base seen at top level.
- **Merged-today signal:** #210 + others moving → main is active; rebase my #208 onto
  latest main before finalizing the import PR.
- **Range of open PRs by type:** security (124, 147), pricing/entitlements (68),
  estimating (65, 143), e2e/CI (146, 145, 58, 64, 93, 140), infrastructure (55),
  docs/ops (25, 34, 192), equipment (210), agent/provider (181, 124).

## 3. Airy codex worktrees — clean except one
All `~/projects/construct-pro-worktrees/*/` are clean (dirty=0) except:
- **`render-service-contract`** — **8 dirty files**, branch `codex/render-service-contract`.
  Needs: commit or revert before further work; check for an open PR (related v2 rendered).
- Branch inventory (all clean, likely PR'd or idle): credential-forwarding-ssrf,
  dependency-audit-gate, doc126, estimating-rpc-recovery, fix-worker-image-runtime,
  job-cost-snapshot, readiness-heartbeat, render-service-contract-v2,
  separate-database-credentials, sp-design, vista-stage-ack.

## 4. Next pickups (recommended, revenue/risk-ranked)
1. **Snap #208 onto #210** — once #210 (export/writer) lands or is rebased, base the
   equipment **import** slice on it (share writer; build parse mirror). Highest-value.
2. **Rescue orphan #67** — open the missing base PR or re-base #67 so the SMS
   service-request work can reach main.
3. **Reconcile `render-service-contract`** — 8 dirty files; decide commit vs revert.
4. **Batch-triage the 19 open PRs** — many look green/ready (124, 147, 68, 65); merge
   in dependency order per stacked-PR discipline.

## Method notes
- Probed via `gh pr list/view/diff` (API) — no pushes, no kills, read-only.
- `gh` works from the Hub (mfethe1). construct-pro clone in
  `/Users/mfethe/openclaw-shared/workspace/construct-pro-work/` (scratch; re-clone per task).
