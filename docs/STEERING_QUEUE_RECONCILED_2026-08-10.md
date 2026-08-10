# STEERING QUEUE — RECONCILED 2026-08-10 (live-verified)

**Author:** Lenny (Hub) · **Date:** 2026-08-10 · **Method:** live SSH + GitHub checks (Rosie gh), not the babysitter projection
**Key finding:** The 2026-08-09 babysitter inventory was **substantially stale**. Several "stalled" items are actually DONE/merged/progressing. Steering should target ONLY the genuinely-open items below.

---

## ✅ DONE since the 2026-08-09 inventory (removed from queue)
| Item | Proof |
|---|---|
| **R3** PR #3036 drift fix | **MERGED** 2026-08-10 10:10Z (`fix(drift+ci)` allow copy detection + profiles bootstrap) |
| **R4** (half) PR #3041 estimation rule kernel | **MERGED** 2026-08-10 10:14Z; only follow-up = file the 9 review findings |
| **P1** construct-pro S14 supabase/db-credential separation | **PR #205 OPEN** (separate database credentials), 0/0 vs origin, fully pushed — the security work itself is committed |
| construct-pro PR #200/#201 (S17 equipment money-visibility) | No longer exist as #200/#201 — superseded by later PRs (#198/199/205/206) |
| construct-pro **#206** gitignore real customer data | **MERGED** 11:00Z — example_files no longer committed (also validates my earlier "don't commit customer Excel" call) |

## 🔴 Truly OPEN / in-flight (the real steering targets)

### S-A. bidcraft **PR #2850** firm cost-library backend — let the Airy codex fleet finish
- State: PR OPEN, `headRefOid ff87f2ba83d4` (= the codex fleet's current HEAD — it IS pushing), `mergeStateStatus: CLEAN`, not draft. Commits moving today (bound import lifecycle, harden import admission/auth, fence uncertain admission cleanup).
- **Best approach:** **DO NOTHING — leave it running.** It's the sole active revenue-path work and it's healthy. Monitor only; nudge only if it goes silent >30 min with uncommitted work.
- Verify: PR merges or at least stays CLEAN.

### S-B. bidcraft **PR #3041** — file the 9 pre-merge review findings
- Root cause findings from Rosie's review were merged unaddressed; they're now just unfiled follow-ups.
- **Best approach:** **claude** — batch-convert the 9 review findings into GitHub issues (one per finding), tag owners. Mechanical, high-value, cheap.
- Verify: 9 issues filed with titles/links.

### S-C. construct-pro **PR #205** (separate database credentials) + **#204** (OpenRouter project key)
- #205: OPEN, stability `BEHIND` — needs a merge-base rebase then a **review signoff** to merge.
- #204 (S16 openrouter-model-team): OPEN, `UNKNOWN` merge state — needs CI/rebase recheck.
- **Best approach:** **claude** — peer-message the owning construct-pro sessions to (1) rebase #205 onto latest main + request the 2nd-agent review, (2) recheck #204 CI. These are the construct-pro P1 release-risk items now that database-cred separation is committed.
- Verify: #205 merges, #204 CI green.

### S-D. construct-pro **009 Equipment & Fleet Maintenance** (the authored spec)
- Spec `009` + full evidence doc committed on Hub (`4dabed0967`), dispatched to Winnie's 4-loop pipeline.
- **Best approach:** **claude** (Winnie, construct-pro equipment lane) — move 009 → ready → implement → verify (browser evidence) → merge → deploy. Uses the newly gitignored example_files as the importer fixture (safe now).
- Verify: 009 PR merged + prod smoke on magnum.construct-pro.net.

---

## ⚠️ Needs a decision (can't auto-steer)
- **protelynx**: winnie `loop3` branch = **46 dirty files** competitive-scan changes + entity/ELN PR trails (#1243/1248/1259/1262/1270/1279/1292, several "partial"). **Await Michael's business-priority call** — commit/PR or prune. Do NOT touch until told.
- **R2 (Mack autopilot spend-cap)**: `mack` alias = this Hub mini; autopilot-main is **2 ahead / 291 behind** — re-running it is low-value until the cost-library (PR #2850) lands. Deprioritize until then.

---

## 🟡 P2 operational (still real, not urgent)
| Item | Best approach |
|---|---|
| bidcraft TS build error `marketing-render/route.ts:26` (Jake) | **claude** — fix args-count, gate green (blocks clean commits) |
| Continuous Progress Mesh nudge→drive | **claude** coordinator — wire babysitter Tier-1 to SendMessage stalled sessions (this video's primitive) |
| Billing monitor stale + ~19 unpaid checkouts (revenue visibility) | monitor rerun: **codex** · checkout UX diagnosis: **claude** |

---

## Recommended first three steering actions (once peer-sessions live)
1. **S-B**: 9 findings → GitHub issues (fast, mechanical, claude).
2. **S-C** #205: peer-message construct-pro session to rebase + get 2nd-agent review to merge.
3. **S-A**: nothing — just set a monitor watch on PR #2850 (nudge only if silent >30 min).

## Evidence discipline
- Every "stalled" item from the babysitter inventory was re-checked live. **Trust live git/gh state, not the report.**
- All changes route through existing PR/merge gates (AGENTS.md trunk-based; construct-pro PIPELINE rule #1).