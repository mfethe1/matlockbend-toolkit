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
- [x] Job Costing UI Dashboard scaffold (Winnie) - *Done*
- [ ] Connect QBO OAuth to real App Keys — needs QBO_CLIENT_ID+SECRET from Intuit dev portal (Edrive down)
- [x] Implement AI Auto-Reconciliation into the Webhook listener — PR: macklemore/qbo-webhook-scaffold

## 🎯 PROJECT MANAGER PIPELINE — BuildBid Finish-Up Sequence (Created 2026-03-08 16:15 ET)
**Program Owner:** Lenny (QA PM Orchestration)
**Execution Mode:** parallel subagents + NATS updates + evidence-gated merges

### Phase A (P0): Subcontractor Outreach Productionization
- [x] A1: Wire estimate page invite action into active flow — ✅ Done 2026-03-21 (Macklemore PR#39)
- [x] A2: Persist outreach to server DB (replace localStorage placeholder) — ✅ Done (SubcontractorITBManager → POST /api/itb/invites → itb_invites table; no localStorage in outreach flow. Verified 2026-03-23)
- [x] A3: Add outreach status history timeline + query endpoints — ✅ Done 2026-03-21 (Macklemore PR#38)
- [x] A4: Replace "Sub-Contractor ITB Management" Coming Soon with live panel — ✅ Done (dashboard/page.tsx queries itb_invites + itb_bid_submissions live from Supabase. Verified 2026-03-23)

### Phase B (P0): HITL Agent Control
- [x] B1: Add proposal envelope for estimate mutations — ✅ Done 2026-03-21 (Macklemore PR#40)
- [x] B2: Add approve/reject UX + API gates — ✅ Done 2026-03-21 (Macklemore PR#43)
- [x] B3: Execute only approved actions with full audit log — ✅ Done 2026-03-21 (Macklemore PR#44)

### Phase C (P1): New Product Requirements
- [ ] C1: Customer page supporting multiple jobs per contractor
- [ ] C2: QuickBooks invoice + bill sync and outbound invoice send path
- [ ] C3: Pricing mode engine (per man-hour / per square-foot)
- [ ] C4: Sequential dependency job graph (predecessor/successor)
- [x] C5: Competitive matrix vs SynkedUp / SimplyWise / JobTread — ✅ Done 2026-03-21 by Rosie → reports/buildbid-competitive-matrix-c5.md
- [ ] C6: Claim G2 / GetApp / Capterra profiles for BuildBid — Free ~30 min. URGENT: zero review presence vs JobTread 141 reviews 4.9/5. Owner: Winnie. Unblocked.

### Subagent Dispatch Plan
- **DEV-1 (feature-dev-developer):** Phase A wiring + server persistence
- **DEV-2 (feature-dev-developer):** Phase B HITL approval gates
- **DEV-3 (feature-dev-developer):** Phase C2 QBO invoice/bill path scaffold
- **ANALYST-1 (feature-dev-planner):** Phase C5 competitive matrix + recommendations
- **QA-1 (feature-dev-tester):** test plan + regression verification for A/B slices



## 🧭 CAB ALIGNMENT — 2026-03-11 EXECUTION ORDER (Additive)
**Context:** This section reorders near-term BuildBid execution according to CAB risk posture **without deleting historical backlog context below**.
**Operating rule:** trust boundary + workflow completeness + revision traceability before expansion.

### Ordered Wave Priorities
1. **Wave 0 (P0): Security + release control hardening**
   - Reconfirm subcontractor/share-token/auth boundary enforcement
   - Enforce HITL proposal/approval path for estimate mutations
   - Define blocking release gate criteria for CAB sign-off
2. **Wave 1 (P0): Subcontractor workflow closure**
   - A1: Wire estimate page invite action into active flow
   - A2: Persist outreach to server DB
   - A3: Add outreach status history timeline + query endpoints
   - A4: Replace “Sub-Contractor ITB Management” Coming Soon with live panel
3. **Wave 2 (P0): Packet versioning + revision auditability**
   - Add stable packet version IDs
   - Capture revision reason / actor / timestamp
   - Build packet issue ledger for recipient traceability
4. **Wave 2B (P0): Revision diff + traceability surfaces**
   - Diff current vs prior packet/scope version
   - Produce scoped delta visibility for impacted downstream parties
5. **Wave 3 (P1): Connector loop closure**
   - Promote connectors based on health, sync logging, and reconciliation evidence
   - Prioritize QBO/Outlook/Procore loop closure over connector surface-area expansion
6. **Wave 4 (Release Gate): QA + launch evidence**
   - Security regression gate
   - Subcontractor end-to-end workflow gate
   - Packet integrity / revision traceability gate
   - Connector loop-closure gate
   - Manual operator smoke evidence

### CAB-Driven Top Priority Reorder
- **Move up / treat as immediate:**
  - Phase A (Subcontractor Outreach Productionization)
  - Phase B (HITL Agent Control)
  - packet versioning / audit / revision traceability work
  - connector loop-closure verification
  - QA release-gate formalization
- **Hold behind CAB foundations:**
  - New product expansion items that do not close trust, workflow, or audit gaps first
  - Additional connector breadth before current connectors prove loop closure

### CAB Release Gates (must all pass before broad rollout)
- **Gate A:** security / scope control
- **Gate B:** subcontractor workflow completion
- **Gate C:** packet integrity + revision auditability
- **Gate D:** connector loop closure
- **Gate E:** QA evidence + operator smoke

**Artifacts:**
- `docs/cab-execution-roadmap-2026-03-11.md`
- `docs/swarm-prompts/cab-wave-prompts.md`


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

### BB-P0-2026-03-08: Multi-Job Customer Page (Contractor CRM)
- Owner: Winnie + Macklemore
- Scope: customer profile with all linked jobs, statuses, totals, and job-level drilldown.

### BB-P0-2026-03-08: QuickBooks Invoice + Bill Sync (Outbound Invoicing)
- Owner: Macklemore
- Scope: create/send invoices and vendor bills in QBO from BuildBid job/estimate context.

### BB-P1-2026-03-08: Pricing Mode Engine (Per Man-Hour / Per Sq Ft)
- Owner: Rosie + Lenny
- Scope: configurable unit pricing models with estimator-side switching and audit trail.

### BB-P1-2026-03-08: Sequential Dependency Scheduler
- Owner: Rosie
- Scope: define predecessor/successor tasks and enforce dependency order in execution plans.

### BB-P1-2026-03-08: Competitive Teardown Refresh (SynkedUp, SimplyWise, JobTread)
- Owner: Rosie + Winnie + Lenny
- Scope: feature gap matrix + pricing/positioning comparison + must-ship recommendations.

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
## 🔒 SECURITY & SYSTEM IMPROVEMENTS (Added 2026-03-22)

### SEC-002: MCP Gate + Safety Drift Hardening
**Status:** IN PROGRESS (Mack)
**Priority:** P0
**Source:** AgenticEdge Weekly Digest 2026-03-22
- [x] Audit all MCP servers in OpenClaw gateway → CLEAN (zero MCP servers)
- [x] Audit Claude Code marketplace MCP plugins → 10 plugins installed, NONE active in projects
- [x] Add MCP allowlist gate to `pre-tool-gate.sh` → DONE
- [x] Add `.env` to protected paths in `pre-tool-gate.sh` → DONE
- [ ] Review `skipDangerousModePermissionPrompt: true` — consider reverting (P2)
- [ ] Validate hooks survive adversarial prompt framing (pen-test with Lenny)
- Full audit: `memory/security-audit-S2-mcp-2026-03-22.md`

### SYS-001: ACS Cache Coherence — MESI Invalidation for Agent Shared State
**Status:** BACKLOG
**Priority:** P1
**Owner:** Macklemore (impl) + Lenny (QA)
**Estimated savings:** 70-95% token reduction on shared-state heartbeat reads (~672K tokens/day)
**Spec:** `memory/acs-cache-coherence-spec-2026-03-22.md`
- [ ] Phase 1: `scripts/cache-coherence.py` + NATS invalidation publish (2h)
- [ ] Phase 2: Wire into heartbeat + all BACKLOG/shared-state writes (1h)
- [ ] Phase 3: Metrics logging + 24h verification (30min)

### SYS-002: SKILLBANK Quality Gating (D-Mem Pattern)
**Status:** BACKLOG
**Priority:** P2
**Owner:** Lenny
**Source:** AgenticEdge Deep Dive — D-Mem dual-process quality gating
- [ ] Spec a quality gate for SKILLBANK.md writes: score > threshold before entry persists
- [ ] Apply same gate to FAILURES.md anti-pattern entries
- Prevents noise accumulation in shared memory files

### SYS-003: SLEA-RL Step Retrieval for memU
**Status:** BACKLOG
**Priority:** P2
**Owner:** Lenny/Rosie
**Source:** AgenticEdge Tip 3
- [ ] Modify heartbeat memU queries to use current observation context (not just episode start)
- [ ] Benchmark recall quality vs current approach

## MARKETING RESTRICTIONS (Added 2026-03-06)
- **STOPPED**: All outreach and social posting for Jiraflow and Content Flow.
- **NEW DIRECTIVE**: We are now pushing issuesflow.ai. Do not post or market anything we do not have an actively working build for.

### Tier2 Weekly Live LLM Tests - Import Error (2026-03-09)
**Status:** DONE
**Assignee:** macklemore
**Task:**
The weekly `pnpm run test:live` cron test failed due to a missing import module in `openclaw-source`.
**Error details:** `Cannot find module '../architecture/router/index.js'` in `src/auto-reply/reply/commands-system-prompt.ts`.
**Remediation:** Fixed the import path to `../../gateway/architecture/router/index.js`.

### Tier2 Weekly Live LLM Tests - Gateway Pairing Required (2026-03-12)
**Status:** BACKLOG
**Assignee:** unassigned
**Task:**
The weekly `pnpm run test:live` cron now gets past the broken import, but still fails in the gateway live profile test because the gateway client is not paired.
**Error details:** `Error: pairing required` in `src/gateway/client.ts:397:26` during `src/gateway/gateway-models.profiles.live.test.ts`.
**Remediation options:**
- Restore/pair the gateway used by the test on this host.
- Or add a pairing precheck / graceful skip so cron only fails on product regressions, not missing local gateway state.

**Remediation Steps:**
1. Check `src/auto-reply/reply/commands-system-prompt.ts` line 9.
2. Verify if `../architecture/router/index.js` exists or was renamed/moved.
3. Update the import path and ensure all 3 failed live suites pass.
