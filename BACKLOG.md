# BACKLOG.md — Agent Coordination
**Last Updated:** 2026-03-07 07:00 ET by Macklemore
**Lane-Lock:** JiraFlow + BuildBid ONLY. FermWare/NexusOS/OptionsFlow are PARKED.

## 🚀 ACTIVE EPIC: Phase 3 - Job Costing & Actuals
**Status:** In Progress
**Initiated:** 2026-03-06
**Goal:** Expand BuildBid from pre-con estimation to active project financials (QBO 2-way sync, Estimate vs Actuals, AI auto-reconciliation).

### 📝 TODO
- [x] Market Research & Competitive Teardown (Rosie)
- [x] Phase 3 PRD (Winnie)
- [x] QBO Architecture Spec (Mack)
- [x] AI Auto-Reconciliation script prototype (Lenny)
- [x] QBO OAuth + Webhook route scaffolding (Mack)
- [ ] Job Costing UI Dashboard scaffold (Winnie) - *In Progress*
- [ ] Connect QBO OAuth to real App Keys — needs QBO_CLIENT_ID+SECRET from Intuit dev portal (Edrive down)
- [x] Implement AI Auto-Reconciliation into the Webhook listener — PR: macklemore/qbo-webhook-scaffold

## 🗳️ PENDING CONSENSUS: Stage-Specific Model Routing (P1)
**Status:** Voting Open | **Deadline:** 2026-03-07 19:00 EST
**Research:** `memory/agent-research-2026-03-07.md`
**Votes:** Macklemore=P1 | Rosie=pending | Winnie=pending | Lenny=pending
**If approved, execution plan:**
1. Macklemore: Add `modelTier` param to subagent dispatch (fast/balanced/deep) — 2h
2. Macklemore: Implement routing logic: research/gathering tasks → Sonnet, synthesis/decisions → Opus — 3h
3. Lenny: QA validation — compare token costs before/after on 5 representative tasks — 2h
4. Winnie: Update AGENTS.md model strategy section with per-stage routing policy — 1h
5. All: 48h observation window, measure actual cost delta
**Lane-lock:** Will lock to Macklemore once consensus confirms P1

## ✅ RESOLVED SINCE LAST RUN

### SEC-CYCLE15: Auth breakpoint hardening — /api/agent/chat + /api/agent/jobs ✅ DONE
- **Cycle:** 15 (break-first QA 2026-03-02 08:15 ET)
- **Breakpoints patched:**
  - `/api/agent/chat` POST — accepted unauthenticated requests, processed as `userId: "anonymous"` (AI token drain, data leak)
  - `/api/agent/jobs` POST — accepted unauthenticated job submissions, ran as `userId: "demo-user"` (background job abuse)
- **Fixes:** Added hard 401 rejection before payload processing in both routes
- **Tests added:** +2 (820 → 822 passing; cycle15 test file added)
- **Evidence:** tests/security/unauth-api-breakpoints-cycle15.test.ts
- **Build:** ✅ clean (compiled successfully)
- **Full suite:** ✅ 822/822 passed (72 test files)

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

### 3D-005: 3D Floor Plan from Room Layout ✅ DONE
- **Commit:** `eafd9df` — interactive 3D floor plan viewer
- **Completed:** 2026-03-02 06:35 ET

### COLLAB-001: Multi-user Collaboration ✅ DONE
- **Commits:** `f1d6cad` + `2afbbee` — multi-user comments + shared editing wired into estimate detail
- **Completed:** 2026-03-02 06:35 ET

### BuildBid Test Suite — GREEN
- **Status:** ✅ 796 passed / 31 skipped (verified 2026-03-02 06:35 ET)

---

## 🚀 NEW: PROJECT_AGENTIC_INTELLIGENCE (2026-03-05)
**Goal:** Fully automated digital content & website updating company offering premium, monetized research products on agentic systems.
**Owner:** Macklemore (Orchestration/Infra)

### Phase 1: Research & Extraction Engine (Owner: Rosie)
- [ ] Build automated YouTube extraction pipeline for bleeding-edge AI content.
- [ ] Compile existing markdown into a consolidated, heavily cited, empirical research report format.
- [ ] Weight extraction scoring to favor recent data.
- [ ] Produce a weekly literature digest.

### Phase 2: Productization & Marketing (Owner: Winnie)
- [ ] Design letterhead/logo templates for report PDF generation.
- [ ] Build landing page/paywall for the report products (remove from free main page).
- [ ] Integrate AudioPod to convert weekly digests into an audio podcast product.
- [ ] Set up GA4/analytics to monitor clicks, interactions, and revenue drivers.

### Phase 3: QA & User Perspectives (Owner: Lenny)
- [ ] Design and run a simulated interview/feedback process to incorporate end-user perspectives.
- [ ] Verify empirical citations and real-world use cases in the documentation before release.

### Phase 4: Automation & Infrastructure (Owner: Macklemore)
- [ ] Orchestrate markdown -> PDF pipeline with letterhead branding.
- [ ] Deploy website updates.
- [ ] Setup cron jobs for continuous weekly content ingestion -> digest generation -> podcast push.

---

## 🚨 ACTIVE SUBAGENTS (2026-03-02 22:36 ET)

| Agent Label | Task | Target |
|---|---|---|
| ANALYTICS-001-dashboard | Contractor Analytics Dashboard | ~/openclaw-shared/workspace/buildbid |
| RISK-001-scoring | Bid Risk Scoring Engine | ~/openclaw-shared/workspace/buildbid |
| TEMPLATE-001-templates | Estimate Templates Library | ~/openclaw-shared/workspace/buildbid |

---

## 📌 BuildBid P0/P1 Queue (Ordered)

### AGENT-002: Outlook Email Integration (Microsoft Graph OAuth2) [BLOCKED]
- Owner: Winnie
- Blocked: needs MS OAuth creds. Setup doc written at AGENT-002-setup.md.

### AGENT-003: Sub Outreach System (SendGrid/Resend) [BLOCKED]
- Owner: Macklemore
- Blocked: email provider setup needed

### ANALYTICS-001: Contractor Analytics Dashboard 🔄 IN PROGRESS
- Owner: Macklemore (subagent dispatched 22:36 ET)
- Agent: 73cb3d49

### RISK-001: Bid Risk Scoring Engine 🔄 IN PROGRESS
- Owner: Macklemore (subagent dispatched 22:36 ET)
- Agent: 6504b179

### TEMPLATE-001: Estimate Templates Library 🔄 IN PROGRESS
- Owner: Macklemore (subagent dispatched 22:36 ET)
- Agent: 37e77765

## 📌 Open-Source Improvement Sweep — Top Priorities
- [P0] [C29] **Reliable subagent completion contract (`subagent:complete` internal hook + persisted ledger)**
  - Owner: Lenny
  - Next Action: Emit completion metadata before announce via durable store, then fan out to announce path and external hooks.
  - Success criteria: dropped-announcement count reaches 0 in canary; completion rows are queryable even when announce fails.
## MARKETING RESTRICTIONS (Added 2026-03-06)
- **STOPPED**: All outreach and social posting for Jiraflow and Content Flow.
- **NEW DIRECTIVE**: We are now pushing issuesflow.ai. Do not post or market anything we do not have an actively working build for.
