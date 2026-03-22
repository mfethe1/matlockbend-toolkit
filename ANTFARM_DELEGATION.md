# ANTFARM_DELEGATION.md — When & How to Delegate to Antfarm

## Decision Gate: Should This Go to Antfarm?

Before starting any multi-step task, every agent MUST run this checklist:

### Route to Antfarm if ALL of these are true:
1. **Multi-agent pipeline needed** — task requires ≥3 distinct phases (plan → implement → verify → test → review)
2. **Deterministic steps** — the workflow maps cleanly to one of: `feature-dev`, `bug-fix`, `security-audit`
3. **Repo-scoped** — work targets a single git repo with clear acceptance criteria
4. **Not time-critical** — can tolerate 15-min cron polling between steps (or force-trigger is acceptable)

### Do NOT route to Antfarm if:
- Single-file edit or quick fix (just do it directly)
- Research/analysis only (no code output)
- Cross-repo orchestration (antfarm is single-repo per run)
- Needs real-time human-in-the-loop during execution
- Task is ambiguous and needs discovery first (do discovery, THEN antfarm the implementation)

## Workflow Selection

| Signal | Workflow | Example |
|--------|----------|---------|
| "build", "add feature", "implement", "refactor" | `feature-dev` | "Add OAuth to IssueFlow API" |
| "fix", "bug", "broken", "regression", "failing" | `bug-fix` | "Fix 500 on /api/v1/projects endpoint" |
| "audit", "security", "vulnerability", "CVE", "harden" | `security-audit` | "Audit IssueFlow for auth bypass vectors" |

## Task String Contract (Non-negotiable)

Before dispatching, the delegating agent MUST construct a task string with:

```
WHAT: <specific deliverable>
REPO: <path to repo>
BRANCH: <base branch>
CONSTRAINTS: <tech stack, patterns to follow, files NOT to touch>
ACCEPTANCE CRITERIA:
- [ ] criterion 1
- [ ] criterion 2
- [ ] criterion 3
```

Vague tasks like "improve the API" are BANNED. Decompose first.

## Delegation Flow

```
Agent receives task
  → Run decision gate (above)
  → If YES:
      1. Write task string with acceptance criteria
      2. Run: node ~/.openclaw/antfarm/dist/cli/cli.js workflow run <workflow-id> "<task string>"
      3. Log delegation to memory: "DELEGATED to antfarm/<workflow-id> run-<id>"
      4. Monitor: check status every 30 min or on next heartbeat
      5. On completion: verify acceptance criteria yourself (no self-marking by antfarm agents)
  → If NO:
      Execute directly per normal AGENTS.md rules
```

## Force-Trigger Policy

- Default: let cron polling handle step advancement (15-min intervals)
- Force-trigger (`cron run <job-id>`) allowed when:
  - User explicitly asks for speed
  - Task is P0/revenue-blocking
  - Current step completed <2 min ago and next agent is idle

## Monitoring & Escalation

- **Stalled step** (>45 min with no progress): force-trigger the agent, then check logs
- **Failed step** (agent marks `step fail`): retry once with `workflow resume <run-id>`
- **2nd failure on same step**: escalate to human with logs + failure reason
- **Run exceeds 4 hours total**: audit for context rot, consider breaking into smaller runs

## Agent-Specific Rules

| Agent | Can Delegate TO Antfarm | Monitors Antfarm Runs |
|-------|------------------------|----------------------|
| **Macklemore** | ✅ feature-dev, bug-fix | ✅ infra-related runs |
| **Lenny** | ✅ security-audit, bug-fix | ✅ ALL runs (QA gate) |
| **Winnie** | ✅ feature-dev | ❌ (delegates, doesn't monitor) |
| **Rosie** | ❌ (analysis only, no code) | ❌ |

## Integration with AGENTS.md

This file is an extension of AGENTS.md execution rules. When conflict exists, AGENTS.md wins.
The decision gate here runs BEFORE the "Start simple" principle — if the task clearly maps to an antfarm workflow, skip the "single model call" step and go straight to antfarm.
