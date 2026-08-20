# Construct Pro — Improvement Plan (FINALIZED, reconciled 2026-08-20)

> **Supersedes** the 2026-08-10 draft. This version reconciles the draft against
> the **live repo on airy** (`/Users/michaelfethe/projects/construct-pro`, `origin/main
> @ 87a9060`) as of **2026-08-20**. Where the loop already executed a recommendation,
> it is marked **LANDED** with its PR/commit evidence; only genuinely open work remains
> actionable. Benchmark: **38/100 is STALE and was never recomputed** — recompute is a
> first-class action below.

**North star (unchanged):** competitive score ≥78/100, every dimension D1–D9 ≥3, ≥4 on
4 of 5 differentiators with D1 (Equipment) and D9 (Price) mandatory. `docs/COMPETITIVE_BENCHMARK.md` is the stop-condition SSOT.

---

## Headline for the day

Since the Aug-10 draft, the loop executed **most of Phases 2, 3 and 4b** — the
equipment-first (D1) and spreadsheet-parity story is now *substantially built* (BLD-02/
05/06/07, EQ-01/02/06/07/12, truck service-due, VEE source, meter seed all LANDED).
**Two things the draft prioritized are still not done, and both are merge-blockers that
only get worse with drift:**

1. **PR #147 `feat/service-principal-actor` is fully built but sitting unmerged and now
   CONFLICTING.** All five units landed on the branch (identity, fencing, key-resolution,
   AND the staged-finalize catalog). ~10,082 insertions. It is the D4 "one write path"
   differentiator — and it is **DIRTY / CONFLICTING** against main. This is actions 1–3 of
   Phase 1 in one branch; landing it closes the biggest strategic gap in one merge.
2. **The honesty gate / competitive eval is still not wired into CI**, and the 38/100
   number was never recomputed. The harness exists (`npm run eval:competitive`,
   `evals/competitive`, `__tests__/competitive`) but CI (`verify` job) does **not** run it.
   The entire plan is scored against a number nobody has re-derived.

---

## Current standing (verified this morning)

- `origin/main` @ **87a9060** (08-14), +~40 merges since the draft. Active everywhere:
  parity matrix refresh, security credential foundation (#252/#253), equipment meter-seed,
  job-costing foundation, truck service-due, location block parse.
- **PR #147** (service-principal): draft, **CONFLICTING**, ~10k+/616 deletions, no
  approving review decision. **Highest-value unmerged branch in the repo.**
- **Magnum production access: DONE.** PR #60 "secure Magnum production access" **merged
  2026-07-30** (pre-draft), plus `magnum-production-release-clean/final` + post-merge auth
  hardening. The "get Magnum signed in" near-term blocker from the draft is **resolved**;
  the real issue now is *shipping the merged build live + demo P0s*, not access.
- **Spreadshelt parity (Phase 4b): largely LANDED.** BLD-02 meter seed (#269/#273),
  BLD-05 maintenance-due (#275), BLD-06 weekly mileage (#250), BLD-07 location block parse
  (#286/#287/#←#), truck service-due (#274), source-aware VEE classifier (#266).
- **Entitlements / D9 seam (#68) and estimating-writes (#65): both developed and in-PR,**
  not yet merged.
- **Docs staleness is real but partly fixed:** #270 parity re-baseline, #282 README.
  `docs/UI_BUILD_GOAL.md` **still marks P4–P7 "Not started" though they have shipped** —
  the exact stale-doc hazard the draft flagged.

---

## Reconcile vs. the Aug-10 phases (evidence)

### Phase 1 — Land the differentiator (agent autonomy)
| # | Item | Status 2026-08-20 |
|---|---|---|
| 1 | Merge `service-principal-actor` behind a gate | **OPEN — CONFLICTING**, draft. Needs rebase + gate + review + merge |
| 2 | Wire `AgentKeyResolver` + key store | **BUILT on #147** (UNIT resolve: `DbAgentKeyResolver`, mint/revoke RPCs) — unmerged |
| 3 | Finalize-tool staging policy (WF-07 core) | **BUILT on #147** (UNIT catalog: staged finalize, org-admin commit, rls_admin-only outcome, default-off, 2-tool allowlist, 60-min window) — unmerged |

### Phase 2 — Demo-readiness P0s
Most equipment/service-queue P0s **LANDED** (EQ-01 #244, EQ-06 #245, EQ-07 #248, EQ-12 #267,
EQ-02 #295, truthful field #238, import seam #239, dev hydration #242, BLD/2-7). The demo the
draft described as "all P0s open" is now **primarily built**. Remaining, verify specifically:
WF-03 Prioritize false-success control, WF-02 Service-Queue filter wiring / auto-refresh,
WF-04 notes+replies persistence, and a **coherent seeded demo dataset with truthful
DEMO_MODE** (no silent fabrication).

### Phase 3 — Revenue gaps
- Crew time cards (#10): domain built (pre-draft); UI status **to confirm** (spec/006 branch).
- Job costing / budget-vs-actual (#11): `parity/85-job-costing`, `codex/issue-85-job-cost-snapshot` — in progress, foundation landed in finance (#198 earlier / #274).
- Daily logs (#12): `parity/88-daily-log` branch exists — in progress.
- Estimating `rpc_*` write layer (#13): **PR #65 `reenable-estimating-writes(-final)` developed** — **open, to gate + merge.**

### Phase 4 — Process rot
- #14 Wire honesty gate into CI + committed run: **STILL OPEN.** Harness exists
  (`npm run eval:competitive`, `evals/competitive`, `__tests__/competitive`) but CI `verify`
  job runs `npx vitest run` only — **not** `eval:competitive`.
- #15 Refresh stale docs on ship: **partial.** #270/#282 done; `UI_BUILD_GOAL.md` still stale (P4–P7 "Not started" though shipped).
- #16 D9 / entitlements: **PR #68 `product-entitlements-foundation` developed** (org product entitlements + enforcement-gap closures) — **open, to gate + merge.**
- #17 De-tenant Magnum + privacy: **partial.** Fixture privacy gate restored (#285); BLD-10 scoping (#288) found a **blocking BLD-02 defect** still to resolve.

### Phase 4b — Winnie's spreadsheet intake — **largely LANDED** (see Current standing)

### Phase 5 — Process/system health
- #23 Build-loop cron: **rosie/cp-loop-reset (#34)** — "disable cron, reset tasks, unblock loop" — in PR; loop was reset/disabled.
- #24 Wire competitive eval into CI + committed run: **STILL OPEN** (same as #14).
- #25 Reconcile loop state (`_loop/DRIVER.md`/`RESUME-STATE.md` stale): addressed by #34 + BLD-10; **confirm rewrite to HEAD before next dispatch.**

### Immediate — Magnum sign-in
- **RESOLVED** (PR #60 merged 07-30). Verb: confirmed.

---

## Final recommended plan (what to ACTUALLY do, in order)

### 1. Land PR #147 (service-principal) — the single highest-value merge
Rebase `feat/service-principal-actor` onto latest `origin/main`, resolve the ~149-file
conflicts, run the FULL gate (`build:libs`, `typecheck`, `lint --max-warnings=0`, root
vitest with live-DB suction, `verify-nonsuper-apply.sh`, `test-estimating-rpc-recovery.sh`),
get one approving review, un-draft, merge. Land actions 1–3 together. **Keep
`CHAT_FINALIZE_STAGING_ENABLED` default-off** through the demo so staging can't surprise a
live buyer.

### 2. Make the score real: wire `eval:competitive` into CI + recompute
Add `npm run eval:competitive` as a `verify` job with `REQUIRE_LIVE_DB=1` and commit its
artifact so D1–D9 is a re-runnable contract. **Then recompute the benchmark** — the 38/100
that drives every decision here is stale and, given how much equipment/fleet (D1) has
shipped, likely materially higher than 38. This is the highest-leverage process fix (items #14/#24).

### 3. Merge the two near-ready revenue/entitlement PRs
- PR **#68** `product-entitlements-foundation` → closes the D9/entitlement seam (Phase 4 #16).
- PR **#65** `reenable-estimating-writes` → restores the hardened estimating write layer (Phase 3 #13; DRIVER.md's documented next slice).
Gate + review + merge both; they turn open code into the "outperform" claim.

### 4. Close the remaining demo P0s (WF-02/03/04 + truthful seed)
Verify specifically: WF-03 Prioritize control (no false success), WF-02 Service-Queue filter
bar + auto-refresh, WF-04 notes/replies persistence, and a coherent seeded demo dataset with
`DEMO_MODE` truthfulness banner. Everything else for the equipment demo is already built.

### 5. Kill the residual process rot
- **Fresh the stale-doc check**: fix `UI_BUILD_GOAL.md` P4–P7 (they've shipped) + add the
  no-rebuild-shipped-features guard (Phase 4 #15).
- **De-tenant carry**: resolve the BLD-02 defect BLD-10 found (#288), keep the fixture privacy
  gate in (#285) (Phase 4 #17).
- **Reconcile loop state + re-arm**: after #1–#3 land, rewrite `_loop/DRIVER.md`/`RESUME-STATE.md`
  to HEAD and re-arm the build-loop cron on the reconciled baseline (Phase 5 #23/#25, via #34).

---

## Decision points a–d — RESOLVED (evidence-backed)

**a. Merge service-principal now vs. after the demo.**
→ **MERGE NOW.** It is fully built, is **not** a demo blocker (default-off staging), and it is
the D4 differentiator + the "one write path" claim. It is already **CONFLICTING**; every day of
drift grows the rebase cost. Landing it behind a green gate is strictly net-positive and
demo-safe (staging stays off).

**b. Finalize-tool policy: agent-staging + role-gated commit vs. human-button-only.**
→ **Adopt the branch's design** (already implemented): agent stages a validated dry-run →
org-admin human commits → outcome is rls_admin-only → 2-tool allowlist → default-off. This IS
the "one write path" claim made real (D4). Keep it feature-flagged OFF through the demo.

**c. Magnum production access / sign-in.**
→ **RESOLVED** — PR #60 merged 2026-07-30 + release branches + auth hardening. The blocker is
no longer *access*; it is shipping the merged build live and finishing the demo P0s (#4).

**d. Winnie's spreadsheets (Phase 4b).**
- (i) Treat the Magnum example_files as the D1 / fleet / service-queue intake seed →
  **RESOLVED BY EXECUTION** — BLD-02/05/06/07 + truck/VEE/mileage all import them today.
- (ii) Separate Equipment MCP (FastMCP+Postgres on airy): source-of-truth or demo prop?
  → **Retire/deprecate it as fleet source-of-truth.** Construct Pro's equipment tables now
  import the same files directly; running both = two competing fleet stacks (the exact risk
  the draft flagged). Make Construct Pro's tables authoritative; keep the MCP only if it is
  genuinely network-integrated, else drop it.
- (iii) MyKomatsu meter sync: pre- or post-demo?
  → **POST-demo.** BLD-05/06 already give meter parity from static logs; live MyKomatsu /
  Komtrax hookup is an integration project (research branch exists), not a demo blocker.

---

*Reconciled 2026-08-20 by Lenny (QA / Contract Enforcement) from live repo evidence on airy.
Draft 2026-08-10 superseded. Commit to main per git-policy after Michael's call on #1/#2 timing; #1–#3 are merge actions for the construct-pro driver (airy).*
