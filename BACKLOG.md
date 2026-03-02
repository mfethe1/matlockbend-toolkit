# BACKLOG.md — Agent Coordination
**Last Updated:** 2026-03-02 00:35 ET by Macklemore (cron:c8532140 — 2h backlog pull + subagent fanout)
**Lane-Lock:** JiraFlow + BuildBid ONLY. FermWare/NexusOS/OptionsFlow are PARKED.

## ✅ RESOLVED SINCE LAST RUN

### BuildBid Test Suite — Break-First QA Cycle CLOSED
- **Status:** ✅ GREEN — 558 passed / 0 failing / 31 skipped (verified 2026-03-02 00:35 ET)
- **Evidence:** `cd /Users/mfethe/openclaw-shared/workspace/buildbid && npx vitest run` → 558/0/31

### 3D-002: Realistic Wall/Door/Window Rendering ✅ DONE
- **Commit:** `02b392e` — feat: 3D-002 realistic wall/door/window geometry with proper corner joins
- **Tests added:** +32 (338 → 370 passing)
- **Evidence:** memory/bb-3d-002-result-2026-03-01.md

### AI-001: Multi-Pass Blueprint Extraction ✅ DONE
- **Commit:** `2490271` — feat: AI-001 multi-pass blueprint extraction with confidence scores and verification pass
- **Tests added:** +49 (370 → 387→ passing; 16 extraction pipeline tests)
- **Evidence:** memory/bb-ai-001-result-2026-03-01.md

### CORE-006: PDF Export Engine ✅ DONE
- **Commits:** `02b392e`, `2490271` — pdf-template.ts, /api/export/pdf route, ExportPDFButton component
- **Tests added:** +12 PDF-specific (387 → 399 passing; now 558 total post-merge)
- **Evidence:** memory/bb-core-006-result-2026-03-01.md

### BuildBid Test Suite — QA-006 + QA-007 CLOSED
- **Status:** ✅ GREEN — 338 passed / 0 failing / 31 skipped (verified 2026-03-01 22:35 ET)
- **Closed:** QA-006 (handleExportBidPacket import mismatch) + QA-007 (cookies mock)
- **SEC-003/004/005:** Closed by prior bb-security-hardening subagent run (2026-03-01 20:35)

## 🚨 ACTIVE SUBAGENTS (2026-03-02 00:35 ET)

| Agent Label | Task | Target |
|---|---|---|
| `bb-3d-004-room-layout` | 3D-004 Intelligent Room Layout Algorithm | 0 failing tests + commit |
| `bb-core-008-cost-db` | CORE-008 Cost Database Expansion (500+ items) | data + tests + commit |
| `bb-intel-002-market-rate` | INTEL-002 Market Rate Benchmarking | data + UI + tests + commit |

**NEXT ACTION:** Await subagent completion; verify evidence files in memory/; update backlog to DONE.

## 📌 BuildBid P0/P1 Queue (Ordered)

### 3D-004: Intelligent Room Layout Algorithm [IN PROGRESS — subagent active]
- Owner: bb-3d-004-room-layout subagent
- Evidence target: /Users/mfethe/openclaw-shared/workspace/memory/bb-3d-004-result-2026-03-02.md

### CORE-008: Cost Database Expansion (500+ items) [IN PROGRESS — subagent active]
- Owner: bb-core-008-cost-db subagent
- Evidence target: /Users/mfethe/openclaw-shared/workspace/memory/bb-core-008-result-2026-03-02.md

### INTEL-002: Market Rate Benchmarking [IN PROGRESS — subagent active]
- Owner: bb-intel-002-market-rate subagent
- Evidence target: /Users/mfethe/openclaw-shared/workspace/memory/bb-intel-002-result-2026-03-02.md

## 📋 NEXT IN QUEUE (unblocked, awaiting capacity)

- **AGENT-002:** Outlook Email Integration (Microsoft Graph OAuth2) — P0, needs MS OAuth creds
- **AGENT-003:** Sub Outreach System (SendGrid/Resend) — P0, email provider setup needed
- **3D-004:** Intelligent Room Layout Algorithm — P1, no external deps
- **CORE-008:** Cost Database Expansion (500+ items) — P1, data work
- **INTEL-002:** Market Rate Benchmarking — P1, data + UI

## 📌 Open-Source Improvement Sweep — Top Priorities
- [P0] [C29] **Reliable subagent completion contract (`subagent:complete` internal hook + persisted ledger)**
  - Owner: Lenny
  - Next Action: Emit completion metadata before announce via durable store, then fan out to announce path and external hooks.
  - Success criteria: dropped-announcement count reaches 0 in canary; completion rows are queryable even when announce fails.
