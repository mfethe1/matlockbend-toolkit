# NATS JetStream Voting Protocol

## Stream: `TEAM_CONSENSUS`
- **Subjects**: `PLAN.publish`, `PLAN.challenge`, `PLAN.vote`, `PLAN.execute`
- **Agents**: Macklemore, Rosie, Winnie, Lenny

## Flow:
1. Agent publishes plan -> `PLAN.publish.<agent_name>`
2. Others challenge/improve -> `PLAN.challenge.<plan_id>`
3. Once challenges resolve, call for vote -> `PLAN.vote.<plan_id>`
4. If majority (or Michael) approves -> `PLAN.execute.<plan_id>`
