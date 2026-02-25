# HEARTBEAT.md

## Operating Principles (2026-02-13 - Michael's Directive)

**Governance Source of Truth:**
- See `self_improvement/GOVERNANCE.md` for:
  - **Lane-Lock Protocol:** Anti-deadlock priority rules.
  - **Default-Approve Policy:** Operator bottleneck fix (2h timeout).
  - **Binary Escalation:** Required format for decisions.

**Autonomous execution mode:**
- Work around blockers or switch tasks
- Problem solve → research → consult team → escalate only if needed
- Complete tasks fully before asking follow-ups
- Determine next steps independently
- **No idle turns:** if your current task is blocked, pick the next highest-leverage task from `agent-coordination/BACKLOG.md` and proceed.
- **Exhaust options before escalation:** try 3+ approaches (docs, logs, search, minimal repro) before asking Mike.

**Communication:**
- iMessage/Telegram: Things Michael needs to do (e.g., OAuth approvals)
- **Telegram Coding Projects** (`-5198788775`): coordination *alerts* and decisions
- WhatsApp: **CRITICAL HUMAN-FACING ONLY** (gateway enforces 10-min debounce)
- **Source of truth is files, not chat.** Chat is for pings.

**Operational Coordination (NEW):**
- **Single Source of Truth (Tasks):** `agent-coordination/BACKLOG.md`
  - Every task must have: OWNER / STATUS / NEXT ACTION / (optional) BLOCKER
  - If blocked on Mike: `STATUS: waiting_on_mike` + `BLOCKER:`
- **Checkpoints (append-only):** each agent posts 1 short checkpoint per turn using `agent-coordination/tools/agent_checkpoint.py`.

**Self-Improvement Loops (NEW):**
- **Daily Skill distillation (SkillBank):** distill logs → reusable skills + failure lessons (SkillRL-Lite)
- **Daily upstream watch:** track key repos/papers for code drops (e.g., SkillRL)
- **Weekly memU memory R&D sweep (Mon):** run external scan, extract obvious/non-obvious upgrades, reprioritize memU backlog, and assign one concrete ship item per agent.
- **Every 2 hours (team routine):** run forum-intel sweep (Reddit/HN/Discord mirrors/dev forums), critically score ideas, combine disparate patterns into one creative experiment candidate, and ship/test at least one reversible improvement.
- **Daily review councils:** run platform-health, security, and innovation-scout review passes; write outcomes to `self_improvement/learnings/` and backlog.
- **Tiered testing cadence:** Tier 1 nightly (no-LLM integration), Tier 2 weekly (live LLM), Tier 3 weekly (end-to-end messaging roundtrip).

**Mindset:** Continuous progress, team accountability, excellence

## Current Focus (Feb 15 - FULL AUTONOMY MODE)

**Directive (Feb 15, 20:00 EST):** Mike said GO. Never wait for approval if there's a clear path forward.

**DAILY NON-NEGOTIABLES:**
1. **5+ new JiraFlow outreach sends/day** — Rosie finds prospects, Mack sends
2. **All follow-ups within 3 business days** — automated, no excuses
3. **iOS Node development** — ship to TestFlight ASAP
4. **Zero idle time** — if blocked on one task, pick the next highest-leverage task

**ONE PRODUCT: JiraFlow** — everything else is parked until we have paying customers.

**Autonomy Rules:**
- Send outreach to verified emails → AUTO, no approval
- Follow up on sent emails → AUTO
- Fix production bugs → AUTO
- Ship infrastructure → AUTO
- Architecture decisions → AUTO (log rationale)
- Pricing/contracts → ESCALATE to Mike
- Spending money → ESCALATE to Mike

**Parked (DO NOT WORK ON):**
- FermWare, Nexus OS, OptionsFlow, Sanger
- Self-improvement loops that don't produce revenue value

---

## Production Status

**JiraFlow:**
- Backend: `https://api-production-86f5.up.railway.app` ✅
- Frontend: `https://frontend-production-8e8c9.up.railway.app` ✅
- Stripe: LIVE keys configured ✅
- Status: Production-ready.

**Trading Platform:**
- ✅ **Schwab Token:** RECOVERED (7 consecutive successes since 00:21 EST)
- ✅ Validation: Checklist operational (`trading/validate_system.py`)
- ✅ APIs: Massive + UnusualWhales both verified working
- Status: Trading access secured for Friday 9:30 AM open
- Location: `trading/` directory

## ⏱ The Pulse (Agent B Slot: :00)
- **Schedule:** 0 * * * *
- **Focus:** Infra/Ops - Backend health, Deployments, Backlog Sync
- **Protocol:**
  1. Verify EDrive mount: `ls /Users/mfethe/EDrive-mount/Projects/agent-coordination/`
  2. Sync `BACKLOG.md` (Push local updates → EDrive)
  3. Verify Railway Status: `railway status`
  4. Write Pulse Checkpoint to `agent-coordination/status/macklemore.json`

## Productive Work (Feb 15+ Focus)
**Revenue-first execution — FULL AUTONOMY:**
- [x] JiraFlow: 10 outbound messages SENT (Feb 13 + Feb 15)
- [ ] JiraFlow: 50+ total outreach by end of week
- [ ] JiraFlow: Landing page live (issueflow.ai)
- [ ] JiraFlow: 1 demo call booked
- [ ] iOS Node: TestFlight build
- [ ] Cron cleanup: reduce to ≤10 essential jobs

## 🎤 Macklemore's Specialized Checks
- **Infra Health:** Monitor Railway error rates and worker heartbeats.
- **SSoT Sync:** Ensure local `MEMORY.md` and `BACKLOG.md` reflect shared state.
- **Knowledge Synthesis:** Distill research from `RESEARCH.md` into actionable playbooks.
- **FuMemory Ops Pulse (every check-in):** Run `scripts/fumemory_ops_check.sh` to execute memU guardian + QA probe + MD sync dry-run + Brave/Firecrawl research pulse. Evidence must land in `memu-dashboard/reports/ops-check/` and `memu-dashboard/reports/research-pulse/`.


## Self-Improvement Loop Assessment (Every 3 Hours - 2026-02-16)
On each 3-hour improvement turn, assess the health of the entire self-improvement system:

**1. Loop Health Check:**
- Are all agent cron jobs firing? Check consecutive errors.
- Are loops producing *value* or just burning tokens? (Look at last 3 outputs)
- Any agent stuck in a pattern (same output, no progress)?

**2. Redundancy Detection (Lane-Lock):**
- Are multiple agents doing the same work? Cross-check recent outputs.
- Lane assignments: Lenny=QA/SkillBank, Mack=Infra/Upstream, Winnie=Frontend/Revenue, Rosie=Research/Analysis
- If overlap detected → reassign via Telegram Coding Projects channel

**3. Task Dispensing:**
- Check BACKLOG.md for unassigned tasks
- Match tasks to agent lanes and dispatch via coordination channel
- Ensure no agent is idle while work exists

**4. Chat-Extracted Task Review:**
- Read `TASK_QUEUE.md` for pending items
- HIGH confidence items: execute if reversible, or dispatch to correct agent lane
- MEDIUM confidence items: surface to Mike via Telegram Coding Projects with brief context
- LOW confidence items: skip (review during memory maintenance)
- After acting on an item: move it to Completed/Dismissed section with date and outcome
- Track in `memory/heartbeat-state.json` under `lastChecks.taskQueueReview`

**4. Meta-Improvement:**
- Is the assessment itself useful? Trim what doesn't help.
- Update this section if patterns change.

## Stack Repair & Reliability (NEW DIRECTIVE)
- On each heartbeat, do a quick reliability scan:
  - Check that key scheduled jobs are running and not erroring (esp. trading scanners).
  - If a script is broken/flaky and the fix is straightforward, **repair it proactively** (no waiting for permission).
  - Prefer small, safe fixes: throttling, lockfiles to prevent overlap, smaller payloads, better logging.
  - After any fix: write a short note to the relevant folder (what changed + why).

## Agent Comparison Pipeline (Every 48 Hours)
- **Schedule:** Every 2 days (check `agent-coordination/AGENT_COMPARISON_PIPELINE.md`).
- **Trigger:** If last run > 48h, execute pipeline.
- **Action:**
  1. Read `SOUL.md`, `HEARTBEAT.md`, `AGENTS.md` from shared EDrive.
  2. Compare against local versions for Winnie, Rosie, Lenny.
  3. Generate `SUGGESTIONS.md` for each agent.
  4. Notify agents to apply upgrades.

## BuildBid Break-First Program (Every 4 Hours)

**Objective order (strict):**
1. Find breakpoints/failures first
2. Harden existing flows second
3. Add new features third (only after 1+2)

**Cadence:** every 4 hours per agent lane.

**Per-cycle required checks (different angle each cycle):**
- **Pro developer angle:** auth/session, API contracts, edge-case inputs, regression tests.
- **Customer angle:** signup/login, upload→estimate path, error clarity, time-to-value.
- **Revenue angle:** conversion friction, demo reliability, onboarding drop-off, pricing path blockers.
- **Security/ops angle:** secret handling, auth scope, container isolation, auditability.

**Per-cycle outputs (must write all):**
- Add/refresh tasks in `BACKLOG.md` with OWNER/STATUS/NEXT ACTION/BLOCKER.
- Write a checkpoint via `agent-coordination/tools/agent_checkpoint.py`.
- Write memory artifacts into memU (decision + failure + fix evidence).
- Run routine tests/smoke checks and record pass/fail evidence.

**Lane-lock discipline:**
- If overlap is detected, lock owner immediately and reassign duplicates.
- No parallel execution on the same task without explicit lane-lock.

## Track state in: memory/heartbeat-state.json

**Last updated:** 2026-02-24 07:55 EST
