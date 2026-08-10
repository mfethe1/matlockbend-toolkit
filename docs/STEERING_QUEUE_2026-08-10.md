# STEERING QUEUE — Unfinished Work to Route (peer-session / websocket dispatch)

**Author:** Lenny (Hub) · **Date:** 2026-08-10 · **Source:** Rosie babysitter session-work-inventory (2026-08-09) + BACKLOG.md (2026-08-08) + construct-pro 009 dispatch
**Purpose:** Get the remaining work done and keep unfinished work moving. This is the input queue for the **cmux / peer-sessions / websocket** dispatch being installed (video oqp6D-ugtX4). Each item says WHO owns it, WHICH system is best-fit (codex vs claude), the concrete next step, and how to verify it's done.
**Routing rule:** pick the session/system most likely to finish it with quality — **claude** for implementation/verification on construct-pro & bidcraft worktrees (already-running sessions), **codex** for parallel/fleet/scale-remediation grind, babysitter for monitoring/nudge.

---

## 🔴 P0 — Revenue-critical, finish first

### R1. bidcraft PR #2850 scale-remediation — let the Airy codex fleet finish
- **Owner/session:** Airy · codex Desktop (S7) — currently LIVE, 315/315 clean, mid production-path review.
- **Best system:** **codex** (already drives it; don't disturb — just monitor + nudge).
- **Next step:** let it finish production-path + standards audit; ensure commits pushed and branch `codex/pr2850-unit-cost-scale-remediation-20260809` updated on the PR.
- **Verify:** PR #2850 head moves / CI green. Kill→flag only if stalled >30 min with no write.

### R2. bidcraft — unblock Mack's morning autopilot (spend limit)
- **Owner/session:** Mack · claude (S8) — BLOCKED on "org monthly spend limit".
- **Best system:** **claude** (it's the autopilot workflow).
- **Next step:** raise the org usage cap (or `/usage-credits`), re-run the 8/8 autopilot window, confirm report delivered.
- **Verify:** autopilot produces its report artifact.

### R3. bidcraft — remediate PR #3036 CRITICAL finding (migration unreachable on #2876)
- **Owner/session:** Rosie · claude (S9..S13 review batch); branch `rosie/fix-drift-copy-detection` already exists locally, ahead 2/behind 12.
- **Best system:** **claude** (Matt-Pocock review skill origin).
- **Next step:** fix the migration-reachability gap on issue #2876, push branch, re-review.
- **Verify:** finding marked addressed; CI green on the branch.

### R4. bidcraft — close the loop on merged PR #3041 (CI + 9 findings)
- **Owner/session:** Winnie · claude (S1, still alive verifying) + Rosie review batch.
- **Best system:** **claude**.
- **Next step:** confirm CI green on merged #3041 (S1 still running); file the 9 pre-merge review findings as follow-up issues.
- **Verify:** CI green + follow-up issues filed.

### R5. construct-pro — 009 Equipment & Fleet Maintenance slice (NEW, evidence-gated)
- **Owner/session:** Winnie · claude 4-loop pipeline; spec `009` already authored + dispatched.
- **Best system:** **claude** (construct-pro equipment lane; existing PM/equipment moat).
- **Next step:** move 009 → ready → implementer (worktree) → verify (browser evidence) → merge PR → deploy Railway/magnum.
- **Verify:** PR merged + prod smoke on `magnum.construct-pro.net`.

---

## 🟠 P1 — High-value / unblocking

### P1. construct-pro — commit + push validated supabase role-grant fix (Airy S14)
- **Owner/session:** Airy · claude (S14, STALLED ~1h at a natural commit point; 2 dirty test files).
- **Best system:** **claude** (already at the finish line).
- **Next step:** **peer-message S14** to commit the validated grant fix (`feat/service-principal-actor`) + dirty tests, push branch. This is a PERFECT first peer-session steering test — small, at a commit point.
- **Verify:** branch pushed; git clean.

### P2. construct-pro — batch-triage stale codex worktree backlog (Airy S15)
- **Owner/session:** Airy · codex worktrees (credential-forwarding-ssrf, dependency-audit-gate, separate-database-credentials, etc.).
- **Best system:** **codex** (batch, mechanical triage).
- **Next step:** merge CI-green branches, close stale ones (esp. `render-service-contract` behind 87).
- **Verify:** stale branches closed; green ones merged.

### P3. construct-pro — commit the two openrouter-model-team fixes + eval-fixture path (Winnie S16)
- **Owner/session:** Winnie · claude (S16, quiet but alive).
- **Best system:** **claude**.
- **Next step:** commit the two fixes (extraction-accuracy-eval, model-refusal-empty-answer) + decide the eval-fixture path (blocked on *data*, not code).
- **Verify:** commits landed; fixture path documented.

### P4. bidcraft — commit/PR uncommitted ads-seo analytics work (Winnie S3)
- **Owner/session:** Winnie · claude (S3 PARKED; uncommitted ads-seo-review playbook+log on wrong branch `design/tokens-refresh`).
- **Best system:** **claude**.
- **Next step:** move the ads-seo docs to a proper branch, commit/PR; finish the `/schedule` dead-code cleanup (user picked draft-PR).
- **Verify:** PR opened for ads-seo docs.

---

## 🟡 P2 — Operational

### O1. bidcraft — fix pre-existing TS build error (Jake)
- `src/app/api/estimate/[id]/marketing-render/route.ts:26` "Expected 3 arguments, got 2" — blocks clean commits via pre-commit hook.
- **Best system:** **claude** (Jake's lane).
- **Next step:** fix, gate green.

### O2. Continuous Progress Mesh — graduate babysitter report→drive (Rosie + Lenny)
- Turn the babysitter from report+kill into **nudge+drive** using the peer-session SendMessage primitive (this video/directive is exactly that). Design already at `docs/CONTINUOUS_PROGRESS_MESH.md`.
- **Best system:** **claude** (Rosie's babysitter) + coordinator.
- **Next step:** once peer-sessions is live, wire tier-1 nudge to SendMessage stalled sessions instead of kill.

### O3. Revenue visibility — rerun billing monitor + fix ~19 expired/unpaid checkouts (Lenny)
- `monitor-billing-conversion.ts` shows stale May data; ~19 recent checkouts unpaid.
- **Best system:** **codex** for the monitor script, **claude** for UX diagnosis.

---

## Watch-list (do not disturb, just monitor)
- **Winnie S2** openrouter-model-team — confirm PR opened (already at "opening PR").
- **Winnie S17** equipment-loop PRs #200/#201 — confirm merged; discard untracked artifacts.
- **protelynx** (TBD): winnie `loop3` branch = **46 dirty files** competitive-scan changes; entity-registry/ELN PR trails (#1243/#1248/#1259/#1262/#1270/#1279/#1292) need merge-or-close. Await business priority call from Michael.

---

## Dispatch cheat-sheet (once cmux/peer-sessions live)
- List sessions: `ListAgents` / `cmux ls`
- Message a named session: `SendMessage` → `claude --name <name>` (start ones we need running with `--name`)
- Fan out parallel work: `/peer sessions` skill (installing on another session)
- Cross-machine steering: enable `remote control` on the target + `/rename`
- **First pilot steering test (recommended):** peer-message Airy S14 to commit its validated grant fix → then R1 monitor. Small, safe, at a commit point — proves the loop before fan-out.

## Evidence calls
- This queue is a projection; **verify each item's live state at dispatch time** (file mtimes / PIDs / git status) before nudging — don't trust staleness blindly.
- Everything routes through the existing PR/merge gates (AGENTS.md trunk-based; construct-pro PIPELINE rule #1 — no direct main push).
