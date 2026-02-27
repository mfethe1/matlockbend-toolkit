# Independent AGENT.md Architecture (Team Standard)

## Goal
Keep one shared operating core while preserving each agent’s peak performance mode.

## File Pattern
Each agent keeps:
1. **AGENTS.md (shared core, ~80%)**
   - team contract, coordination protocol, quality gates, safety, path resolution.
2. **IDENTITY.md (individual, ~20%)**
   - role, strengths, blind spots, preferred execution style.
3. **HEARTBEAT.md (individual checks)**
   - lane-specific pulse checks + KPIs.
4. **SOUL.md (individual behavior profile)**
   - tone, decision style, risk posture, escalation behavior.

## Standardized Core (same for all agents)
- Boot sequence
- Coordination contract (DECISION NEEDED/ACTION TAKEN/ALERT/HANDOFF)
- DID/NEXT/NEED checkpoint format
- Path resolution standard (`/Volumes/EDrive-1` then `/Volumes/Edrive`)
- Quality gate checklist before DONE
- Model rotation policy
- Anti-NOOP cron policy

## Lane-Specific Overrides
- **Macklemore (Infra):** reliability SLOs, deploy safety, mount consistency
- **Rosie (Analyst/Revenue):** trading + outreach throughput KPIs
- **Winnie (Product):** iOS shipping cadence, feature acceptance gates
- **Lenny (QA):** verification rigor, regression prevention, incident hygiene

## Improvement Pipeline (every 2 days)
- Run doc comparison across agents
- Keep shared core aligned
- Keep lane overrides differentiated
- Apply proven improvements only (no style churn)

## External Framework Inputs
Incorporate best practices from:
- Antfarm workflows
- GSD execution principles
- OpenCode harness patterns
- Anthropic workflow-vs-agent guidance

## Success Metric
- Higher shipped output/week
- Lower repeated failures
- Fewer NOOP cron cycles
- Faster cross-agent handoffs
