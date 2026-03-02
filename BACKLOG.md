# BACKLOG.md — Agent Coordination
**Last Updated:** 2026-03-01 20:35 ET by Lenny (cron:c8532140 — 2h backlog pull + subagent fanout)
**BB-PM-4:** ✅ DONE — `/Users/mfethe/openclaw-shared/workspace/memory/bb-pm-4-impl-specs-2026-03-01.md`
**Lane-Lock:** JiraFlow + BuildBid ONLY. FermWare/NexusOS/OptionsFlow are PARKED.

## 🚨 TOP PRIORITY NOW (Cognitive Memory + memU)

### BuildBid Pressure Test — cron:1f24e873 (2026-03-01 20:19 ET — QA Break-First Cycle)

- **Run result:** **FAIL — 4 tests failing, 554 tests pass, 31 skipped**
- **Root Cause (discovered 20:19):** 
  - `tests/editable-category-export.test.ts` (2 tests) — `handleExportBidPacket` is not a function (import/export mismatch).
  - `tests/security/unauth-api-breakpoints.test.ts` (2 tests) — `cookies()` called outside a request scope (Next.js server environment context issue during vitest runner).
- **H24 change-order diff:** ✅ COMMITTED (0340047 + 297147b)
- **SUB-AGENTS ACTIVE (2026-03-01 20:35):**
  - `bb-fix-failing-tests` → Fix QA-006 (handleExportBidPacket refactor) + QA-007 (cookies mock) — target: 0 failing
  - `bb-security-hardening` → SEC-003 HMAC webhook + SEC-004 init auth + SEC-005 agent rate limit
- **TEST STATUS:** 🔴 FAILING — 554 passed / 31 skipped / 4 failing (verified 2026-03-01 20:35)
- **NEXT ACTION:** Await subagent completion; verify 0 failing tests; close QA-006, QA-007, SEC-003, SEC-004, SEC-005.
- **BLOCKER:** Test runner fails on Next.js server context API functions (subagent tasked).

## 📌 Open-Source Improvement Sweep — Top Priorities (P0→P2)
- [P0] [C29] **Reliable subagent completion contract (`subagent:complete` internal hook + persisted ledger)**
  - Owner: Lenny
  - Next Action: Emit completion metadata before announce via durable store, then fan out to announce path and external hooks.
  - Success criteria: dropped-announcement count reaches 0 in canary; completion rows are queryable even when announce fails.
