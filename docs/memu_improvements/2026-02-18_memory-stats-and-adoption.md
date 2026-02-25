# memU Improvement Proposal (2026-02-18)

## Problem observed (Audit)
Today memU contains **65 memories total** across only two agent_ids:
- `shared`: 54
- `macklemore`: 11

Agents with **0 stored memories** (not yet adopted / not writing):
- `winnie`
- `rosie`
- `lenny`
- *(and any other agent_ids we expect to exist)*

Right now, detecting “0 memories” requires out-of-band knowledge of expected agent ids.

## Proposed improvement (ONE concrete change)
### Add a first-class **stats/coverage** endpoint + optional “expected agents” registry

**Goal:** Make adoption + health measurable and automatable.

### API: `GET /api/v1/memu/stats`
Returns:
```json
{
  "total": 65,
  "by_agent": [
    {"agent_id":"shared","count":54,"last_created_at":"2026-02-18T...Z"},
    {"agent_id":"macklemore","count":11,"last_created_at":"2026-02-18T...Z"}
  ],
  "by_namespace": [
    {"namespace":"knowledge","count":...},
    {"namespace":"memory-research","count":...}
  ],
  "expected_agents": ["macklemore","winnie","rosie","lenny","shared"],
  "coverage": {
    "missing_agents": ["winnie","rosie","lenny"],
    "agents_with_zero": ["winnie","rosie","lenny"]
  }
}
```

### Where do `expected_agents` come from?
Pick one (in order of simplicity):
1. **Config env var** on the API service: `MEMU_EXPECTED_AGENTS=shared,macklemore,winnie,rosie,lenny`
2. New table `memu_expected_agents(agent_id primary key, created_at)` with a simple admin endpoint to manage it.

### Implementation notes
- SQL can be a single aggregation query (or two):
  - `SELECT agent_id, COUNT(*) as count, MAX(created_at) as last_created_at FROM memu_memories GROUP BY agent_id;`
  - `SELECT namespace, COUNT(*) as count FROM memu_memories GROUP BY namespace;`
- Coverage: compute server-side by comparing aggregated agent list with `expected_agents`.
- Add `GET /health` unchanged; `GET /stats` becomes the new “operational dashboard primitive”.

### Why this is the best next step
- It’s **measurable** (adoption and drift becomes a number).
- It enables automation (cron can alert when an agent stops writing memories).
- It’s low risk (read-only endpoint).

## Follow-ups (not part of this change)
- Add a per-agent “memory write middleware” in OpenClaw so each agent writes at least 1 memory/day.
- Add dedupe/consolidation job once memory volume grows.
