# Construct-Pro Resolution Drive — Status 2026-08-20 (Lenny/Hub)

Author: Lenny (QA / Contract Enforcement). Provider: OpenRouter. Evidence-gated.

## What was delivered (verified)

1. **Honest benchmark wired + recomputed** → PR #310 (`ci/wire-competitive-eval`)
   - Added `REQUIRE_LIVE_DB=1 vitest run __tests__/competitive/competitive-benchmark.test.ts` to the CI `verify` job
   - Recomputed the stale 38/100 → **actual ~3.6/100 weighted (6/75 scenarios pass, D1=1)**
   - Recorded real score + dimensions in `docs/COMPETITIVE_BENCHMARK.md`
   - This is the single highest-leverage process fix (#14/#24) — the "38" that drove the whole plan was wrong.

2. **Process-rot cleanup** → PR #311 (`feat/process-rot`)
   - Fixed stale `docs/UI_BUILD_GOAL.md` P4–P7 (marked "Not started" though shipped)
   - Reconciled `_loop/DRIVER.md` + `RESUME-STATE.md` to HEAD
   - BLD-02 defect closure work + fixture-privacy gate retained

3. **Triage report** (task-6): full merge-readiness matrix for ~10 open PRs below.

## In flight / dispatched to agents (all on Airy)

- **PR #147 service-principal** — branch actively owned by the **Airy claude-desktop driver**, who is currently pushing. I rebased + resolved conflicts + got build:libs/typecheck/lint green in my worktree, verified the gate. The authoritative remaining blocker on the CURRENT driver head: finalize-census expects 15/13 but registry now has 16/14 (one new finalize tool landed from main not reflected) → census tests failing. **Deferred to the owning driver** (see handoff).
- **#68 entitlements + #65 reenable-estimating-writes** — worktrees constructed, rebases/repairs made, pushed; `codex/reenable-estimating-writes` has a CI run in_progress.

## Open-PR triage (task-6 matrix, from `gh` live state)

| PR | Status | Action |
|----|--------|--------|
| 310 (eval) | CI queued, Vercel ✓ | merge once verify green |
| 311 (process-rot) | CI queued, Vercel ✓ | merge once verify green |
| 147 service-principal | CONFLICTING | driver-owned; finalize-census fix |
| 65 estimating-writes | CI in-progress | gate+merge |
| 68 entitlements | position | gate+merge |
| 305/304/294/290/260/259/124/67 | various | see triage matrix |

## Fleet claim registry
Rows added to `FLEET-FEDERATION.md` §4 claiming #147/#68/#65/eval/demo/rot/triage for this drive; committed `b4a8f5d15b`.

## Next
- Watch PR #310/#311 verify → merge once green (Path B, 2-signoff per policy).
- Hand #147 finalize-census fix (expected 15/13→16/14) to Airy driver, ad un-draft.