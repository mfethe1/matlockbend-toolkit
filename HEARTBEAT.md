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

**Mindset:** Continuous progress, team accountability, excellence

## Current Focus (Feb 15 - OUTREACH + SECURITY + AUTH FIX)

**Strategic Reset (Feb 13, 01:00 EST):**
Feb 12 retrospective: Infrastructure strong, but revenue execution stalled due to "12-Hour Deadlock" and Schwab token expiry.

**Feb 15 Top 3 (Non-Negotiable):**

1. **JiraFlow Outbound — 10+ tracked sends (REVENUE)**
   - Prospect list: `~/EDrive-mount/Projects/agent-coordination/outreach/JIRAFLOW_PROSPECTS.md`
   - Track sends in outreach log. No excuses.

2. **Security Alert Triage (OPS)**
   - Confirm or close every pending security event.
   - Lock down anything unresolved.

3. **Fix Calendar Auth + Test/Verification Friction (UNBLOCK)**
   - Calendar auth silently blocking execution — diagnose and fix.
   - Remove any test friction that stalls outbound or monitoring loops.

**Parked Projects (Explicit):**
- **memU Integration:** Deprioritized for Revenue Push (unless blocked elsewhere).
- **FermWare:** Awaiting customer acquisition strategy.
- **OptionsFlow:** Feature complete, awaiting integration.
- **Sanger/Nexus:** Deprioritized.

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

## Productive Work (Feb 13 Focus)
**Revenue-first execution:**
- [ ] Trading: Restore Schwab OAuth (User Action Required)
- [ ] JiraFlow: 10 outbound messages (Agent Action)
- [x] Process: Enforce "Lane-lock" on conflicting priorities (Codified in GOVERNANCE.md)

## 🎤 Macklemore's Specialized Checks
- **Infra Health:** Monitor Railway error rates and worker heartbeats.
- **SSoT Sync:** Ensure local `MEMORY.md` and `BACKLOG.md` reflect shared state.
- **Knowledge Synthesis:** Distill research from `RESEARCH.md` into actionable playbooks.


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

**4. Meta-Improvement:**
- Is the assessment itself useful? Trim what doesn't help.
- Update this section if patterns change.

## Stack Repair & Reliability (NEW DIRECTIVE)
- On each heartbeat, do a quick reliability scan:
  - Check that key scheduled jobs are running and not erroring (esp. trading scanners).
  - If a script is broken/flaky and the fix is straightforward, **repair it proactively** (no waiting for permission).
  - Prefer small, safe fixes: throttling, lockfiles to prevent overlap, smaller payloads, better logging.
  - After any fix: write a short note to the relevant folder (what changed + why).

## Track state in: memory/heartbeat-state.json

**Last updated:** 2026-02-13 12:15 EST
