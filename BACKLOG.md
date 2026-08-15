# BACKLOG.md — Agent Coordination (single ranked queue)

**Last Updated:** 2026-08-08 by Lenny
**Primary Focus:** BuildBid revenue + adoption | RareAgent.work growth | Michael PA | Release risk
**Provider of record:** OpenRouter (`OPENROUTER_API_KEY`). Kimi = experimental; re-pin to OpenRouter on 402.
**Source of truth:** execution truth lives in the durable run ledger / evidence; BACKLOG.md is the human coordination projection.

---

## ⭐ Ranked Queue (owner · priority · status · next action)

Rank by business impact: **revenue blocker → customer adoption → release risk → operational risk → later.**

### 🔴 Revenue (P0)
- [ ] **Continuous Progress Mesh (agent-continuity)** — turn Rosie's babysitter from report+kill into nudge+drive so bidcraft/BuildBid/construct-pro/protelynx repos get continuous progress across opencode/openclaw/Hermes/codex/Claude Code sessions. Design: `docs/CONTINUOUS_PROGRESS_MESH.md`. Co-owners: Rosie (owner) + Lenny (Hub). Status: DRAFT, advisory mode only.
- [ ] **QBO OAuth real app keys** — blocked on `QBO_CLIENT_ID`/`QBO_SECRET` from Intuit dev portal. Owner: Macklemore.
- [ ] **QuickBooks invoice + bill sync (outbound invoicing)** — BuildBid P1. Owner: Macklemore.
- [ ] **BuildBid checkout→paid conversion** — ~19 recent checkouts expired/unpaid; recurring $79/mo exists (1 active sub). Diagnostics = check Stripe Checkout config, then UX. Owner: Lenny.
- [ ] **Billing monitor — STALE copy** — bidcraft monitor is ALIVE (daily cron; latest.json 2026-08-15 08:00Z: $79/mo active sub, 1 expired checkout last30d). Only `buildbid/reports/billing-monitor/` copy is stale (2026-05-13). Verify dashboard reads the fresh bidcraft path, then retire/align the stale buildbid copy. Owner: Lenny.

### 🟠 Customer adoption / growth (P1)
- [ ] **Claim G2 / GetApp / Capterra profiles for BuildBid** — zero review presence vs JobTread. Owner: Winnie.
- [ ] **RareAgent.work growth** — content pipeline, SEO, traffic/conversion monitoring. Owner: Winnie + Rosie.

### 🟡 Release risk (P1)
- [x] **Live-LLM gateway pairing failure** — RESOLVED 2026-08-08. Root cause: failure lives in `openclaw-upstream` (clone of upstream openclaw) gated behind `OPENCLAW_LIVE_GATEWAY` env, which is unset → live suite is `describe.skip`, not running. Actual Hermes gateway healthy (Telegram+Discord connected). Not a live incident.
- [x] **Winnie Ollama endpoint reachable** — RESOLVED 2026-08-08. Endpoint is UP (verified from Hub + Rosie, exit 0). Weekly-test flag was cold-start >30s timeout or model-list mismatch. Winnie currently has `llama3.2:3b, gemma3:27b, Qwen3.6-35B, gemma-4-12B`; team docs reference cascade-2/qwen3/nemotron — align model list or raise test timeout. Owner: Macklemore.
- [ ] **BuildBid revenue-critical QA** — activation, checkout, auth, outbound invoicing (Lenny release-quality gate). Owner: Lenny.

### 🔵 Operational risk (P2)
- [ ] **Fix pre-existing TS build error** — `bidcraft src/app/api/estimate/[id]/marketing-render/route.ts:26` `Expected 3 arguments, but got 2` (fails pre-commit tsc; unrelated to recent docs commit c30e5020). Owner: Jake. Blocks clean commits via hook.
### 🔵 Operational risk (P2)
- [ ] **Persisted subagent completion ledger** — durable completion record before announce; evidence-gated. Owner: Lenny.
- [ ] **Provider preflight + monitor freshness checks** (fail loudly on 402/401/stale). Owner: Lenny.
- [ ] **OpenRouter/Kimi credential audit across all 4 hosts** + create scoped tokens. Owner: Macklemore.
- [ ] **Federation enforcement** — claim repo/PR in FLEET-FEDERATION.md before touching; Hub probes for Rosie/Winnie/Airy reachability. Owner: Lenny.

---

## 🗄️ Archive (superseded / completed — kept for reference)

> History from v1 (pre-2026-08). Retained for audit; not in the active queue.

### Resolved work (multi-cycle)
- **SEC-CYCLE15/14** auth endpoint hardening — done, 822/822 tests.
- **Phase A** Subcontractor Outreach Productionization (A1–A4) — done.
- **Phase B** HITL Agent Control (B1–B3) — done.
- **C5** competitive matrix vs SynkedUp/SimplyWise/JobTread — done (Rosie).
- **AI-002 / REPORT-002 / 3D-004 / CORE-008 / INTEL-002 / 3D-005 / COLLAB-001** — done.
- **Antfarm security-audit workflow** hardening (oracle gate, scanner contract, timeout patch) — done, runs #54–#59 validated.

### Parked / deprecated
- **BuildBid Finish-Up backlog** (C1 multi-job customer page, C3 pricing mode, C4 dependency graph) — parked behind revenue P0.
- **PENDING CONSENSUS: Stage-Specific Model Routing** — superseded by provider-of-record policy (2026-08-08).
- **Open-Source Improvement Sweep** — parked.
- **Old heartbeat/memU health-check log noise** (March 2026) — removed.

### Historical context
- **CAB ALIGNMENT 2026-03-11** execution waves — archived; release-gate criteria folded into AGENTS.md v2 quality gates.
- **PROJECT_AGENTIC_INTELLIGENCE (2026-03-05)** — parked, no active owner.
- **Marketing restrictions (2026-03-06)** — still current: **push issueflow.ai**; do not market what we don't have a working build for.

---

## Change log
- **2026-08-15 (Lenny/Hub):** Corrected billing-monitor item — bidcraft monitor verified ALIVE (daily); only buildbid copy stale. Updated status/lenny.json to current lane + P0 priorities.
- **2026-08-09 (Lenny/Hub):** Added Continuous Progress Mesh design (`docs/CONTINUOUS_PROGRESS_MESH.md`) + queued as P0. Draft for review with Rosie; advisory mode only.
- **2026-08-08 (Lenny):** v1 → v2. Collapsed 3× duplicated header, archived history, ranked single queue, added provider-of-record + fail-loud policy, added Tier-0 items from LENNY-OPERATING-PLAN.md audit.