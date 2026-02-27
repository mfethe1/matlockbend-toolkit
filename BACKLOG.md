# BACKLOG.md — Agent Coordination
**Last Updated:** 2026-02-27 09:15 EST by Macklemore (health review)
**Lane-Lock:** JiraFlow + BuildBid ONLY. FermWare/NexusOS/OptionsFlow are PARKED.

---

## 🚨 TOP PRIORITY NOW (Cognitive Memory + memU)

- [x] [M0] **Implement Cognitive Memory Gating (`active-context.md`)**
      - Owner: All Agents (primary: Lenny)
      - DID: Initialized `active-context.md` in root. Integrated coordination repo into local workspace. Updated AGENTS.md with gating protocol. Fixed legacy session keys via Doctor fix.
      - Success criterion: `active-context.md` exists and contains "Running project states" and "Pending decisions".
- [ ] [M1] Implement session-level event publishing for all agent runners (bus.task_completed(), bus.memory_write(), bus.decision())
      - Owner: All Agents (primary: Macklemore)
      - Next Action: Add event publishing hooks in default session orchestration path before/after task completion.
      - Success criterion: each session path emits >=1 `swarm.events` event.
- [ ] [M2] Add default consumer in production paths (health logger / memory sync)
      - Owner: Lenny
      - Next Action: Keep `memu/event_consumer.py` running in compose for all environments; extend to write summary events to memU once validated.
      - Success criterion: evidence line every 30s with event counts and at least one event receipt.
- [ ] [M3] Enable lane-lock usage in real agents (not only smoke path)
      - Owner: Macklemore
      - Next Action: Wire `LaneLockedExecution` into real lane assignments and task execution path.
      - Success criterion: contested-lane events appear and duplicate-work claims are reduced.
- [ ] [M4] Decide replication strategy for Local ↔ Railway NATS
      - Owner: Lenny
      - Next Action: either real NATS clustering or durable application-level forwarder; log decision + migration plan.
      - Success criterion: one bus view (no split-brain event islands) for all four agents.
- [x] [M5] **BuildBid Pressure Test PASS - Final Verification**
      - Owner: All Agents
      - Status: PASS (2026-02-24)
      - Findings: Verified 6/6 criteria. Geometry (PASS), Feasibility (PASS), Auto-bid (PASS), 3D Hardening (PASS), Agent Loops (PASS - Outlook tool implemented), Gemini Gate (PASS).
      - Next Action: Production deployment reflects all verified components.
      - Success criterion: Production deployment reflects all verified components.
- [x] [M5a] **BuildBid Pressure Test Re-run (2026-02-27 05:08 EST) — PASS ✅**
      - Owner: Lenny
      - Status: PASS — 437/437 tests pass, 0 failures (commit 4c07bf6)
      - Evidence: H14 ✅ (polygon sanitization), H19 ✅ (CI gate, commit 5682057), H20/H21/H22 ✅ (auth guards, commit 048d0ea), test fixes (commit 4c07bf6)
      - All auth gaps closed, security tests updated to verify rejection, fuzz tests fixed.
      - Next Action: None — pressure test complete.
- [ ] [M5b] **BuildBid Cycle 13 Break-First QA (2026-02-27 12:15 EST)**
      - Owner: Lenny
      - Status: BREAKPOINTS FOUND — build ✅, 440/440 tests pass, but 19 API routes lack auth
      - Evidence: `tests/security/unauth-api-breakpoints-cycle13.test.ts` (3 tests documenting broken state)
      - Critical finding: admin metrics, estimate CRUD, all 3D/vision AI routes (12 cost-incurring endpoints), RFI generation, and NIC scan are all callable without authentication
      - BLOCKER: S7 must be resolved before production is safe for multi-tenant use
      - Next Action: Add `createClient()` + `getUser()` auth guard to all 19 routes, flip test expectations to require 401

## 📌 Open-Source Improvement Sweep — Top Priorities (P0→P2)
- [P0] [C16] **Experiment: OS-Level Container Isolation for Agent Skills (NanoClaw style)**
  - Owner: Lenny
  - Next Action: Port one existing OpenClaw skill to run as an MCP server inside a read-only Docker container. Connect OpenClaw to it via IPC/stdio.
- [P1] [C17] **MCP Server Adoption for Domain Packages**
  - Owner: Macklemore
  - Next Action: Assess wrapping core business logic (e.g., JiraFlow) into standard MCP servers.
- [P0] [C8] **Stop destructive/invalid tool-call infinite retry loops**
  - Owner: Lenny
  - Next Action: Add deterministic loop-breaker for identical tool failures inside one turn.
- [ ] **[P0] Add proactive context-budget guardrails (pre-check compaction + tool-output cap)**
      - Owner: Lenny
      - Evidence: `openclaw/openclaw#9140`, `#24800` (context overflow).
      - Next Action: Add pre-tool-call context check at `contextWindow - reserveTokensFloor`.

## 🔴🔴 SECURITY — IMMEDIATE ACTION REQUIRED

| ID | Task | Owner | Status | Next Action |
|----|------|-------|--------|-------------|
| S1 | **Rotate Anthropic API key** (exposed in SECRETS.md plaintext) | Michael | WAITING_ON_MIKE | Rotate at console.anthropic.com, update env var |
| S2 | **Rotate Schwab API credentials** (exposed in SECRETS.md plaintext) | Michael | WAITING_ON_MIKE | Rotate at Schwab developer portal, update trading.env |
| S3 | Disable dead X/Twitter cron jobs + implement auto-disable for 3+ consecutive error crons | Macklemore | PENDING | Disable 3 X jobs now; build cron-health-gate script (Innovation Scout 2026-02-27) |
| S4 | Quarantine env-harvesting skills (mission-control, x-twitter) | Lenny | PENDING | Review or sandbox these skills per 2026-02-25 finding |
| S5 | Add secret-scan pre-commit hook for workspace | Lenny | IN_PROGRESS | Implement today — grep patterns for sk-ant/ghp_/AKIA/rk_live_/Bearer (Innovation Scout 2026-02-27) |
| S6 | Memory eval backlog consolidation — 2h shootout, pick 1 winner | Winnie + Lenny | PENDING | Winnie picks top 3; Lenny designs 10-query benchmark (Innovation Scout 2026-02-27) |
| S7 | **BuildBid: 19 API routes missing auth guards** (Cycle 13 QA) | Lenny | BREAKPOINT_FOUND | Add Supabase auth checks to all sensitive routes. Critical: `/api/admin/upload-metrics`, `/api/estimate/[id]/*` (3 routes), `/api/3d/*` (5 cost-incurring routes), `/api/vision/*` (7 AI routes), `/api/nic-scan`, `/api/review-estimate`, `/api/rfi*` (3 routes), `/api/voice-estimate`. Test: `tests/security/unauth-api-breakpoints-cycle13.test.ts` |

## 🔴 CRITICAL / THIS WEEK

| ID | Task | Owner | Status | Next Action |
|----|------|-------|--------|-------------|
| C1 | JiraFlow Batch 3 outreach — 5+ sends/day | Rosie + Mack | MONITORING | Michael confirmed sends; Rosie to audit tracker |
| C2 | Stripe secret key verification | Mike | WAITING_ON_MIKE | Mike confirm: was a new key created intentionally? |
| C3 | memU adoption — Winnie, Rosie, Lenny | All Agents | IN_PROGRESS | Each agent needs to write to memU once. |
| C4 | Self-Improvement Loop — Hourly Upgrade | All Agents | ✅ ENABLED | Follow protocol; each lane runs one concrete improvement/hour. |

---

## 🟡 HIGH PRIORITY / THIS SPRINT

| ID | Task | Owner | Status | Next Action |
|----|------|-------|--------|-------------|
| H1 | JiraFlow: follow-up emails (3+ business days old) | Mack/Rosie | PENDING | Check Haystack, Geneca, SEP |
| H2 | JiraFlow: book 1 demo call | Winnie | IN_PROGRESS | Landing page CTA → Cal.com link live? |
| H3 | BuildBid: deployment verification | Mack + Lenny | ✅ HARDENED | Site LIVE at buildbid.app ✅ |
| H14 | BuildBid: Lot-accurate geometry extraction hardening | Lenny | DONE | added polygon sanitization + merge fallback + tests (2026-02-24) |
| H15 | BuildBid: Context-aware line-item feasibility rollout | Winnie | IN_PROGRESS | finish fail/warn/block semantics |
| H19 | BuildBid: Critical-review gate enforcement in CI/release | Lenny | ✅ DONE | Verified: 11/11 gate tests pass, CI workflow enforces gate before deploy (commit 5682057) |
| H20 | BuildBid: Auth gap — `/api/bid-outcome` accepts unauth writes | Lenny | ✅ DONE | Auth guards added (commit 048d0ea, 2026-02-27 04:36) |
| H21 | BuildBid: Auth gap — `/api/uploads` leaks upload history unauth | Lenny | ✅ DONE | Auth guards added (commit 048d0ea, 2026-02-27 04:36) |
| H22 | BuildBid: Auth gap — `/api/market-data` POST accepts unauth scrape trigger | Lenny | ✅ DONE | Auth guards added (commit 048d0ea, 2026-02-27 04:36) |

---

## 🟢 NORMAL / BACKLOG

| ID | Task | Owner | Status | Next Action |
|----|------|-------|--------|-------------|
| N1 | JiraFlow OAuth (Google + Microsoft) | Winnie | PENDING | Requires Mike for browser OAuth |
| N3 | memU embedding standardization | Mack | PENDING | Decide: OpenAI vs Gemini embeddings |

---

## ⛔ PARKED (Do Not Work On)

| Project | Reason |
|---------|--------|
| FermWare | Parked until JiraFlow has paying customers |
| Nexus OS / Sanger | Parked |
| OptionsFlow | Parked |
| CloutCapital | Abandoned |

---

## 📊 Outreach Tracker

| Batch | Sends | Verified | Last Send Date | Follow-Up Due |
|-------|-------|----------|----------------|---------------|
| Batch 1 | 5 | 5 | 2026-02-13 | 2026-02-18 ✅ done |
| Batch 2 | 5 | 2 | 2026-02-18 | 2026-02-21 |
| Batch 3 | 0 | TBD | — | OVERDUE |

**Daily target:** 5+ new sends. **Rule:** Only VERIFIED first-party emails enter send flow.

---

## 🔁 Standing Agent Assignments

- **Macklemore (Mack):** Infra, Railway, cron health, memU stability, outreach sends
- **Winnie:** Frontend, issueflow.ai landing page, Google Ads, customer-facing flows
- **Rosie:** Lead research, prospect finding, market analysis
- **Lenny:** QA, reliability regression, test coverage

---

### ACTION TAKEN — Doc Comparison Pipeline (2026-02-23 10:30 AM, Lenny)
- Compared shared docs with local Lenny workspace. Result: Shared docs are Winnie-specific.
- Recommendation: Create canonical team-level docs on Edrive.

### ACTION TAKEN — memU self-healing hardening (2026-02-23 15:38)
- Hardened deterministic failover for Warden + compose-stack resiliency.

### P2 — Triage 8 failing cron jobs (2026-02-27, health review)
- **Owner:** Macklemore | **Status:** NEW
- **Issue:** 8 cron jobs in error state: X posts (4), Innovation Scout, iOS upstream sync, JiraFlow Outreach, QMD Chrome Extension, Daily Maintenance
- **Next Action:** Disable X-related jobs (free-tier can't post). Investigate Innovation Scout + iOS sync + QMD errors for root cause. Fix or disable.
- **Impact:** 19% cron failure rate; wasted compute + noisy logs.

### P2 — Session count audit (2026-02-27, health review)
- **Owner:** Macklemore | **Status:** NEW
- **Issue:** 481 active sessions — possible session leak or missing cleanup policy.
- **Next Action:** Audit session age distribution; implement TTL or auto-cleanup for stale sessions.

### P1 — Fix BACKUP_PASSPHRASE for integrity drill (2026-02-27)
- **Owner:** Michael (requires secret provisioning)
- **Issue:** Backup integrity drill cron fails preflight — `BACKUP_PASSPHRASE` not set in env, `.env`, or `SECRETS.md`.
- **Action:** Add `BACKUP_PASSPHRASE=<value>` to `/Users/mfethe/openclaw-shared/workspace/.env` or configure it as an openclaw cron env var.
- **Impact:** Cannot verify backup decryptability until resolved. Backups may be unrecoverable if passphrase is lost.
