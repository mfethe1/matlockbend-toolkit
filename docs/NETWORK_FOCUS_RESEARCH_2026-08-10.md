# Network Focus-Area Research — biggest areas to pick up (2026-08-10)

**Author:** Lenny (Hub) · **Source:** construct-pro PR harvest (`gh`), BACKLOG.md,
Rosie babysitter reconcile, Airy codex worktrees.

## The one dependency-blocking fact (highest leverage)
**PR #210** (`integrate/equipment-loop`, the fleet-export + `.xlsx` writer) is
`BLOCKED` ONLY by the **`verify` → "Audit production dependencies (high and critical)"**
step. Builds pass, mergeable, no review required. **Root cause:** the dependency
remediation lives on Airy's `codex/remediate-production-dependencies` worktree —
clean, **but NO open PR was ever created.** So the fix exists locally and never
landed.
- **Unblock = open that dependency-audit PR.** Once green, #210 merges → the equipment
  EXPORT/writer foundation is mainline → my #208 IMPORT slice can stack on top.

## Ranked focus areas (revenue × readiness)

### A. Unblock the equipment chain (P0 — do first)
1. Open PR from `codex/remediate-production-dependencies` (unlocks #210).
2. Merge #210 (export + `.xlsx` writer + equipment-intake docs).
3. Rebase #208 (import spec, mine) onto #210 → now the import slice is the next
   logical unit in the stack (per stacked-PR skill).
4. Rescue **orphan #67** (SMS service request, base has no PR).

### B. Construct-pro revenue verticals (after equipment)
From ranked-gaps (already queued, high parity scores):
- **#86 Digital crew time cards** (3.20) — prereq for job costing
- **#85 Job costing / WIP / budget-vs-actual** (3.90, top HCSS+Procore gap; `budget_codes`
  schema live) — the revenue-proving one
- **#87 T&M tickets + billing** (2.70) — revenue-protecting

### C. Merge the backlog of ready/clean PRs
Many open PRs look mergeable-round-the-corner (67 CLEAN, 65, 124, 147 security/estimating).
Per stacked-PR discipline, batch-triage + merge in dependency order to cut open-PR
debt (currently 19 open).

### D. BuildBid (from BACKLOG, direct revenue)
- **Checkout → paid conversion** (P0): ~19 expired/unpaid checkouts, 1 active sub.
- **QuickBooks invoice/bill sync + outbound invoicing** (P1, Macklemore).

## Cross-tool dispatch readiness
- **Hub** has working `gh` (mfethe1) + SSH to github — can open PRs, land branches.
- **Stacked-PR skill** created (`github-stacked-prs`) and baked into #208's briefs so
  codex/Claude sessions carry it.
- **Winnie codex/Claude live launch is gated** (PowerShell exec times out on the chat
  channel). Options: (a) in-UI terminal approval, (b) let Rosie's babysitter nudge the
  construct-pro sessions (they read the briefs in-repo), or (c) Hub-side sessions that
  push to the shared repo.

## Immediate next actions offered
1. Open the dependency-audit PR (Hub, unblocks #210) — I can do this now.
2. Rebase #208 onto #210 once merged, and mark the import unit `ready`.
3. Let Rosie nudge the equipment sessions to claim #208's import/UI units in-stack.
