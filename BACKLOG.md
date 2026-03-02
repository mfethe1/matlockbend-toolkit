# BACKLOG.md — Agent Coordination
**Last Updated:** 2026-03-02 04:35 ET by Macklemore (BuildBid 2h backlog cron — subagents dispatched)
**Lane-Lock:** JiraFlow + BuildBid ONLY. FermWare/NexusOS/OptionsFlow are PARKED.

## ✅ RESOLVED SINCE LAST RUN

### SEC-CYCLE14: Auth breakpoint hardening (4 routes) ✅ DONE
- **Cycle:** 14 (break-first QA 2026-03-02 04:16 ET)
- **Breakpoints patched:**
  - `/api/agent/outlook-sync` GET+POST — leaked env config, allowed anonymous trigger
  - `/api/outreach` POST — unauthenticated sub outreach dispatch
  - `/api/scope-check` POST — unauthenticated scope completeness analysis
  - `/api/reports/customer` POST — unauthenticated customer report generation
- **Tests added:** +5 (747 → 752 passing; cycle14 test file added)
- **Evidence:** tests/security/unauth-api-breakpoints-cycle14.test.ts
- **Build:** ✅ clean (no errors)
- **Full suite:** ✅ 752/752 passed

### AI-002: Scope Gap Detection API + UI Panel ✅ DONE
- **Commit:** `644aa6e`
- **Tests added:** +26 (680 → 706 passing)
- **Evidence:** memory/bb-ai-002-result-2026-03-02.md

### REPORT-002: Enhanced Customer-Facing Report ✅ DONE
- **Commit:** `e40b43e`
- **Tests added:** +41 (706 → 747 passing)
- **Evidence:** memory/bb-report-002-result-2026-03-02.md

### 3D-004: Intelligent Room Layout Algorithm ✅ DONE
- **Commit:** `e5e40fa` — bin-packing + spring relaxation + overlap resolution + neighbor detection + validation
- **Tests added:** +75 (558 → 633 passing; room-layout.test.ts 39/39)
- **Evidence:** memory/bb-3d-004-result-2026-03-02.md

### CORE-008: Cost Database Expansion (500+ items) ✅ DONE
- **Commit:** `9e95c96` — 503 items across 20+ CSI divisions, cost-lookup.ts, 47 tests
- **Tests:** 633 → 680 passing
- **Evidence:** memory/bb-core-008-result-2026-03-02.md

### INTEL-002: Market Rate Benchmarking ✅ DONE
- **Commit:** `26422ef` — 83 benchmark rates (CSI Div 01–28), 6 regional multipliers, BenchmarkPanel React component
- **Tests added:** +36 (market-benchmarks.test.ts 36/36)
- **Evidence:** memory/bb-intel-002-result-2026-03-02.md

### BuildBid Test Suite — GREEN
- **Status:** ✅ 747 passed / 0 failing (verified 2026-03-02 02:45 ET)

---

## 🚨 ACTIVE SUBAGENTS (2026-03-02 04:35 ET)

| Agent Label | Task | Target |
|---|---|---|
| 3D-005-floor-plan-integration | 3D Floor Plan from Room Layout | ~/openclaw-shared/workspace/buildbid |
| COLLAB-001-collaboration | Multi-user Comments + Shared Editing | ~/openclaw-shared/workspace/buildbid |

---

## 📌 BuildBid P0/P1 Queue (Ordered)

### AGENT-002: Outlook Email Integration (Microsoft Graph OAuth2) [BLOCKED]
- Owner: Winnie
- Blocked: needs MS OAuth creds. Setup doc written at AGENT-002-setup.md.

### AGENT-003: Sub Outreach System (SendGrid/Resend) [BLOCKED]
- Owner: Macklemore
- Blocked: email provider setup needed

### 3D-005: 3D Floor Plan from Room Layout 🔄 IN PROGRESS
- Owner: Macklemore (subagent dispatched 04:35 ET)
- P1, no external deps (room-layout.ts + FloorPlan3D exist, need integration)
- Agent: 3D-005-floor-plan-integration

### COLLAB-001: Multi-user collaboration (comments, shared editing) 🔄 IN PROGRESS
- Owner: Macklemore (subagent dispatched 04:35 ET)
- P1, no external deps
- Agent: COLLAB-001-collaboration

## 📌 Open-Source Improvement Sweep — Top Priorities
- [P0] [C29] **Reliable subagent completion contract (`subagent:complete` internal hook + persisted ledger)**
  - Owner: Lenny
  - Next Action: Emit completion metadata before announce via durable store, then fan out to announce path and external hooks.
  - Success criteria: dropped-announcement count reaches 0 in canary; completion rows are queryable even when announce fails.
