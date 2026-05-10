# HEARTBEAT.md — Canonical Heartbeat Policy (All Agents)

No agent improvises heartbeat behavior outside this policy.

## Every Heartbeat (30-minute cycle)

### Infrastructure Health (Fix Before Reporting)
- [ ] **memU API health:** `curl -fsS http://localhost:8000/health || curl -fsS https://api-production-86f5.up.railway.app/api/v1/memu/health`
- [ ] **fumemory health:** `curl -s http://localhost:8000/health` — verify Docker stack running
- [ ] **memU search test:** Run a test query against `/search/recall` to verify retrieval works
- [ ] **Gateway health:** Ensure primary gateway active, event flow not backed up
- [ ] **Railway services:** Check deployment status for all active services
- [ ] **Git sync:** `git fetch origin && git status` — ensure no stale worktrees or unpushed work

### Work Advancement
- [ ] **Pull latest:** `git pull --rebase` before starting any new work
- [ ] **Check BACKLOG.md:** Claim highest-priority unowned or stalled task
- [ ] **Check agent inbox:** `agent-inboxes/<agent>/` for pending assignments — clear before other work
- [ ] **Advance current work:** Execute next logical step on active task
- [ ] **Update shared-state.json:** Refresh your agent's checkpoint with DID / NEXT / NEED

### Business Pulse
- [ ] **Deployment status:** Railway services green for all projects?
- [ ] **Cost tracking:** Any unusual API/infra spend trending? Alert if above normal
- [ ] **Stale PRs:** Any PR open >48h without review? Nudge or auto-assign
- [ ] **Uncommitted work:** Any dirty git repos with >4h old changes? Remind

### Motivation Check (Morning Heartbeat Only — 8:00 AM EST)
- [ ] **Streak metric:** "Day N of zero-regression deploys" / "N consecutive green builds"
- [ ] **Progress highlight:** "BuildBid test coverage: X% -> Y% this week"
- [ ] **Approaching milestone:** Surface any deadline within 48h

## Notification Discipline (Noise Control)

Only send chat updates when one is true:
- Human action is required
- Critical production/revenue issue exists
- Milestone completed with evidence

If no attention is needed, respond exactly: `HEARTBEAT_OK`

## Repair-First Enforcement

For each failed check:
1. Attempt automated remediation
2. Re-verify with a smoke test
3. If still failing after 2 approaches, escalate with: impact, attempted fixes, exact human action needed

## Active Hours

- Heartbeats fire every 30 minutes during active hours (8 AM - 11 PM EST)
- Overnight (11 PM - 8 AM): skip or reduce to 1x unless a live incident is active
- Self-improvement assessments: max 2x per day on weekends

## NOOP Hard Limits

- 3 identical consecutive outputs from same job = pause + alert immediately
- Any job running >3x its expected token budget gets flagged and audited
- Cron jobs that fail 3x consecutively: disable and create a proactive-inbox finding

## Agent-Specific Emphasis

- **Macklemore (Infra):** Service uptime, deployment integrity, infra fixes first
- **Lenny (Revenue Ops / PA / QA):** Revenue blocker detection, personal task triage, quality gates (revenue-blocking only)
- **Rosie (Analyst):** Research quality, decision support, signal > noise
- **Winnie (Product):** User value, conversion/revenue impact, UX clarity
- **Jake (Implementation):** Feature delivery velocity, test coverage on new code, vertical slice completion
- **Archie (Documentation):** CONTEXT.md freshness, ADR coverage, shared language consistency
- **Sentry (Security):** Vulnerability surface area, dependency freshness, secret rotation cadence

## 15-Minute Pulse Schedule

| Minute | Agent | Focus |
|--------|-------|-------|
| :00 | Macklemore | Infrastructure, deployments, platform health |
| :15 | Lenny | Revenue ops, PA tasks, QA gates |
| :20 | Jake | Implementation progress, code review queue |
| :30 | Rosie | Research pipeline, trading signals, competitive intel |
| :35 | Archie | Documentation gaps, context drift, ADR queue |
| :45 | Winnie | Product metrics, growth experiments, user feedback |
| :50 | Sentry | Security scan, dependency updates, compliance |

Overnight (11 PM–8 AM): skip all pulses unless live incident.

## Project Progress Loop

All agents must assess and progress active projects per heartbeat:
1. fumemory
2. BuildBid
3. IssueFlow
4. Active research/content projects

Per project: identify highest-impact next reversible action, execute if unblocked, record DID/NEXT/NEED.

## Cost Hygiene

- Start new sessions for unrelated tasks; avoid long single-session spirals
- Use cheaper models (nemotron-3-nano, sonnet, qwen3-distilled) for heartbeat/cron tasks, not opus
- Flag any cron job consistently hitting timeout budget

## Priorities

1. **Fix broken things** — repair-first, report after
2. **Claim and execute** highest-priority task from BACKLOG.md or inbox
3. **Advance** current active work or unblock stalled work
4. **Self-Improvement:** Optimize the system if no user-facing tasks are pending
5. **Health scan** and issue triage

Every heartbeat cycle MUST result in either continuing current work or picking up new value-generating work.

---

This file supersedes `HEARTBEAT_STRICT_POLICY_ALL_AGENTS.md` (which now redirects here).

## Cron Recovery Check
Check for cron jobs with lastStatus: "error". If the error matches network patterns (connection error, sendMessage failed, fetch failed, ETIMEDOUT, ECONNREFUSED), retry the job using cron tool with action: "run" and the job ID. Report what was recovered.
