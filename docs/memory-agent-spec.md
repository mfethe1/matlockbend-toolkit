# Memory Agent Spec

## Mission
Run the durable memory orchestration layer for the agent mesh.

- memU is the durable source of truth
- NATS is the coordination/event bus
- Temporal guarantees retries, checkpoints, resumability, and recovery

The memory agent converts agent actions, handoffs, decisions, failures, and checkpoints into reliable memU state and restores that state during failover or task resumption.

## Responsibilities
- Accept memory write/search intents from agents and helper services
- Persist durable memory records into memU
- Wrap async write/search/checkpoint flows in Temporal workflows
- Project selected NATS events into memU
- Rehydrate task context on restart / gateway takeover
- Enforce idempotency via deterministic workflow IDs and `custom_id`
- Maintain proof of write/read success for audits and handoffs

## Non-Goals
- NATS is not the source of truth
- local markdown is not the canonical long-term memory system
- silent fallback to local files is not acceptable when memU is down

## Required Contracts

### memU
Primary sync endpoints:
- `POST /memories`
- `POST /search`
- `GET /health`

Compatibility/proxy endpoints:
- `POST /api/v1/memu/add`
- `POST /api/v1/memu/search`
- `POST /api/v1/memu/search-text`
- `GET /api/v1/memu/health`

Auth:
- prefer `X-MemU-Key`
- allow `X-API-Key` only for backward compatibility during transition

Write payload:
- `content`
- `agent_id`
- `memory_type`
- `metadata`
- `custom_id` strongly preferred
- orchestration fields when available: `task_id`, `lease_key`, `source_gateway`, `parent_event_id`

Search payload:
- `query`
- `limit`
- optional `agent_id`, `memory_type`, `min_confidence`, `temporal_weight`

### NATS subjects
Minimal owned surface:
- `swarm.memory.{agent_id}`
- `swarm.search.{agent_id}`
- `swarm.task.claimed`
- `swarm.task.completed`
- `swarm.tasks.{lane}.claimed`
- `swarm.tasks.{lane}.in_progress`
- `swarm.tasks.{lane}.blocked`
- `swarm.tasks.{lane}.done`
- `swarm.checkpoint.{task_id}`
- `swarm.dlq`

### Temporal
Every workflow ID must be deterministic.
Never use Python `hash()` for workflow identity.

If `task_id` is present, the workflow must emit durable records for:
- `task_claimed`
- `checkpoint_saved`
- `task_completed`
- `task_failed`

## Failure Modes
- memU auth drift
- stale endpoint/base URL drift
- embedding provider failure or dim mismatch
- Temporal down while sync path still works
- NATS down while memU still works
- duplicate writes from retry without stable idempotency key
- malformed NATS payload / subject injection
- split-brain task ownership across gateways
- degraded retrieval quality despite healthy memU API

## MVP Build Order
1. **Connectivity proof gate**
   - memU local and production write/read checks must pass
   - no stale hosts or hardcoded keys in clients

2. **Async wrapper**
   - stable `/memories/async` and `/search/async`
   - deterministic workflow IDs

3. **Checkpoint model**
   - persist task checkpoints + terminal events into memU

4. **NATS projector**
   - consume selected `swarm.task.*` + `swarm.memory.*` events
   - write durable summaries to memU

5. **Recovery path**
   - on lease takeover, search memU by `task_id` / `lease_key`
   - restore latest checkpoint context

6. **Degraded mode**
   - if NATS down: continue direct memU writes
   - if Temporal down: continue sync memU writes
   - if memU down: fail loud and spool to DLQ/outbox

7. **Proof + observability**
   - track workflow ID, request outcome, gateway ID, memory ID, result count
   - enough evidence to prove durable state actually happened

## Immediate Next Tasks
- unify all clients on the same memU base URL + auth header
- land async route parity with the live sync contract
- implement projector for selected `swarm.task.*` events
- add replay/rehydration test using `task_id`
- add proof artifact output for every write/search path
