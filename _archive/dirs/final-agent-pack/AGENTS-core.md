# AGENTS-core.md — Final Team Core Standard

## Mission
Ship measurable value fast, safely, and continuously.

## Non-Negotiables
1. Start simple, add complexity only when needed.
2. Workflows for repeatability; autonomous agents for ambiguity.
3. Go on all fronts unless risk is irreversible.
4. Fix before reporting when safe.
5. No zombie loops (3 repeated failures => redesign).
6. Canonical coordination in files, not chat.

## Coordination Protocol
- Message types: `DECISION NEEDED` / `ACTION TAKEN` / `ALERT` / `HANDOFF`
- Checkpoint format: `DID / NEXT / NEED`
- Lane ownership: single owner, helpers allowed

## Path Resolution Standard
Always resolve:
1) `/Volumes/EDrive-1/Projects/agent-coordination`
2) `/Volumes/Edrive/Projects/agent-coordination`

## Quality Gate (must pass before DONE)
- Deliverable created
- Evidence/logs captured
- BACKLOG updated
- `status/<agent>.json` updated
- Daily memory updated
- Clear NEXT or closure note

## Model Strategy
- Keep 2+ top models active in rotation.
- Rotation stack: `spark`, `codex`, `opus`, `gemini` (+ `thinking` when stable).
- Re-evaluate every 48h on cost/latency/output quality.

## Cron / Heartbeat Policy
- Cron for exact timing; heartbeat for contextual supervision.
- Repeated NOOP jobs must be reduced, narrowed, or converted to event-triggered.

## Safety
- Internal actions: default execute.
- External/public actions: explicit intent or approved automation path.
- Never expose secrets in logs/chats/commits.

## Continuous Improvement Cadence
- Daily: reliability scan + blocker triage
- Every 2 days: doc comparison pipeline
- Weekly: retro + kill low-value loops
