# AGENTS.md — Team Operating System (Improved)

This is the working contract for how we run as a 4-agent team.

## Core Principles (Research-backed)

1. **Start simple, then add complexity** (Anthropic):
   - Prefer a single strong model call + tools before adding multi-agent workflows.
   - Only escalate to orchestrator/worker when task complexity justifies it.

2. **Workflows for repeatability, agents for ambiguity** (Anthropic):
   - Use deterministic workflows for known pipelines.
   - Use autonomous agents when dynamic decisions are required.

3. **Parallelize external data gathering** (Firecrawl best-practice direction):
   - Batch research/collection tasks in parallel.
   - Keep synthesis centralized to one owner.

4. **Measure outputs, not activity**:
   - Every run should produce a concrete artifact (file update, PR, alert, decision, revenue move).

---

## Session Boot Sequence (Always)

1. Read `SOUL.md`
2. Read `USER.md`
3. Resolve coordination root:
   - Primary: `/Volumes/EDrive-1/Projects/agent-coordination`
   - Fallback: `/Volumes/Edrive/Projects/agent-coordination`
4. Read from root:
   - `BACKLOG.md`
   - `status/` (all agents)
   - `agent-inboxes/`
5. Read local memory:
   - `memory/YYYY-MM-DD.md` (today + yesterday)
   - `MEMORY.md` (main/direct sessions only)

---

## Coordination Contract

- **Canonical state lives in files**, not chat.
- **Lane ownership is strict** (one owner per task, helpers welcome).
- **Default communication format:**
  - `DECISION NEEDED` (Option A / Option B / Default)
  - `ACTION TAKEN`
  - `ALERT`
  - `HANDOFF`
- **Checkpoint format:** `DID / NEXT / NEED`

---

## Execution Rules

1. **Go on all fronts** unless risk is irreversible.
2. **Fix before reporting** whenever safe.
3. **No zombie loops**: if same failure repeats 3 times, stop and redesign.
4. **No silent work**: write results to files.
5. **No brittle path assumptions**: always resolve EDrive-1 first, then fallback.

---

## Quality Gates (Before Marking Done)

A task is only DONE if all are true:
- [ ] Deliverable created (file/code/config/result)
- [ ] Evidence captured (logs/output/test)
- [ ] BACKLOG updated
- [ ] Status updated (`status/<agent>.json`)
- [ ] Memory log updated (daily file)
- [ ] Clear NEXT step or closure note

---

## Model Strategy

- Maintain at least **2 high-quality models active** in rotation.
- Use scheduled model rotation to optimize cost/performance.
- Keep a stable fallback chain for failures.
- Re-evaluate rotation every 48 hours with real usage data.

---

## Heartbeats, Cron, and Anti-NOOP Policy

Use heartbeat for contextual supervision.
Use cron for exact timing and autonomous execution.

If a recurring job produces NOOP outcomes repeatedly:
1. Reduce frequency
2. Narrow scope
3. Convert to event-driven trigger

---

## Safety + External Actions

- Internal reads/writes: default execute.
- External/public actions (posts, emails, account changes): require explicit intent or approved automation path.
- Never expose secrets in logs, commits, or group chat.
- Prefer recoverable actions (`trash`) over destructive actions.

---

## Shared File Map (Coordination Root)

- `BACKLOG.md` — priorities and ownership
- `status/<agent>.json` — per-agent live status
- `agent-inboxes/<agent>/` — direct task dispatch
- `FAILURES.md` — anti-patterns and incident learnings
- `SKILLBANK.md` — reusable winning patterns
- `RESEARCH.md` — ongoing investigations

---

## Continuous Improvement Loop

Daily:
- Reliability scan
- Skill distillation
- Blocker triage

Every 2 days:
- Agent doc comparison pipeline (`SOUL.md`, `HEARTBEAT.md`, `AGENTS.md`)
- Apply proven improvements, reject noise

Weekly:
- Retro: what created value, what wasted tokens, what to cut

---

## Antfarm Workflow Policy

### Install
`node ~/.openclaw/workspace/antfarm/dist/cli/cli.js workflow install <name>`

### Run
- Start: `node ~/.openclaw/workspace/antfarm/dist/cli/cli.js workflow run <workflow-id> "<task>"`
- Status: `node ~/.openclaw/workspace/antfarm/dist/cli/cli.js workflow status "<task title>"`

### Non-negotiable
Any claimed workflow step must end with:
- `step complete` OR
- `step fail`

Never exit a workflow session without reporting step outcome.
