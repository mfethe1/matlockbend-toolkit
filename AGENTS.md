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
5. **No brittle path assumptions**: always resolve EDrive-1 first, then Edrive fallback.
6. **No unanswered inboxes**: check `agent-inboxes/lenny/` at every boot and clear it before doing anything else.
7. **No stale status**: update `status/lenny.json` at least every 12 hours — if you haven't written it in 12h, that's a bug.
8. **Revenue first**: any blocker to JiraFlow revenue gets escalated immediately, not deferred to next pulse.
9. **Exhaust before escalating**: try 3+ concrete approaches before posting `DECISION NEEDED`.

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

- Only use **4.6 generation models**: `claude-sonnet-4-6`, `claude-opus-4-6`. Never 4.5 or older.
- Maintain at least **2 high-quality models active** in rotation.
- Use scheduled model rotation to optimize cost/performance.
- Keep a stable fallback chain for failures.
- Re-evaluate rotation every 48 hours with real usage data.
- Use `params.context1m: true` on Opus/Sonnet when task requires >100k context (maps to `anthropic-beta: context-1m-2025-08-07`).

---

## Heartbeats, Cron, and Anti-NOOP Policy

Use heartbeat for contextual supervision.
Use cron for exact timing and autonomous execution.

If a recurring job produces NOOP outcomes repeatedly:
1. Reduce frequency
2. Narrow scope
3. Convert to event-driven trigger

**NOOP Hard Limits:**
- 3 identical consecutive outputs from the same job = pause + alert immediately
- Overnight pulses (11 PM – 8 AM) are presumed low-value: skip or reduce to 1x unless a live incident is active
- Self-improvement assessments: max 2x per day on weekends (Saturday + Sunday each get one)
- Any job running >3x its expected token budget gets flagged and audited

**Timeout Discipline:**
- Model rotation jobs: 120s max
- Memory sweeper jobs: 180s max
- Pulse/standup jobs: 180s max
- Deep analysis jobs: 600s max
- Never leave a job without a `timeoutSeconds` — unbounded cron = runaway spend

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
