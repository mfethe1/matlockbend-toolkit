# BACKLOG.md — Agent Coordination
**Last Updated:** 2026-03-01 22:37 ET by Macklemore (cron:c8532140 — 2h backlog pull + subagent fanout)
**Lane-Lock:** JiraFlow + BuildBid ONLY. FermWare/NexusOS/OptionsFlow are PARKED.

## ✅ RESOLVED SINCE LAST RUN

### BuildBid Test Suite — Break-First QA Cycle CLOSED
- **Status:** ✅ GREEN — 558 passed / 0 failing / 31 skipped (verified 2026-03-02 00:17 ET)
- **Evidence:** `cd /Users/mfethe/openclaw-shared/workspace/buildbid && npm run build && npx vitest run` → Build success, Tests: 558/0/31
- **Notes:** Breakpoint discovery and hardening flows are green.

### BuildBid Test Suite — QA-006 + QA-007 CLOSED
- **Status:** ✅ GREEN — 338 passed / 0 failing / 31 skipped (verified 2026-03-01 22:35 ET)
- **Evidence:** `cd /Users/mfethe/bidcraft && npx vitest run` → 338/0/31
- **Closed:** QA-006 (handleExportBidPacket import mismatch) + QA-007 (cookies mock)
- **SEC-003/004/005:** Closed by prior bb-security-hardening subagent run (2026-03-01 20:35)

## 🚨 ACTIVE SUBAGENTS (2026-03-01 22:37 ET)

| Agent Label | Task | Target |
|---|---|---|
| `bb-3d-002-wall-geometry` | 3D-002 Realistic Wall/Door/Window Rendering | 0 failing tests + commit |
| `bb-ai-001-extraction` | AI-001 Multi-pass Blueprint Extraction | 0 failing tests + commit |
| `bb-core-006-pdf-export` | CORE-006 PDF Export Engine | 0 failing tests + build pass + commit |

**NEXT ACTION:** Await subagent completion; verify evidence files in memory/; update backlog to DONE.

## 📌 BuildBid P0/P1 Queue (Ordered)

### 3D-002: Realistic Wall/Door/Window Rendering [IN PROGRESS — subagent active]
- Owner: bb-3d-002-wall-geometry subagent
- Evidence target: /Users/mfethe/openclaw-shared/workspace/memory/bb-3d-002-result-2026-03-01.md

### AI-001: Multi-Pass Blueprint Extraction [IN PROGRESS — subagent active]
- Owner: bb-ai-001-extraction subagent
- Evidence target: /Users/mfethe/openclaw-shared/workspace/memory/bb-ai-001-result-2026-03-01.md

### CORE-006: PDF Export Engine [IN PROGRESS — subagent active]
- Owner: bb-core-006-pdf-export subagent
- Evidence target: /Users/mfethe/openclaw-shared/workspace/memory/bb-core-006-result-2026-03-01.md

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
