# Shared State Fabric v1 (Blended Solution)

## Goal
Eliminate cross-gateway information gaps by combining:
- **JetStream/NATS** for low-latency event propagation and replay
- **NATS KV** for ephemeral live coordination state
- **memU** for durable semantic memory and query

## Design

### Rail 1 — Event Truth (JetStream)
- Stream: `STATE_EVENTS`
- Subjects:
  - `state.task.*`
  - `state.decision.*`
  - `state.memory.*`
  - `state.health.*`
- Required fields on every event:
  - `event_id` (UUID)
  - `gateway_id`
  - `agent_id`
  - `event_type`
  - `entity_id`
  - `ts`
  - `version`
  - `payload`

### Rail 2 — Live Whiteboard (NATS KV)
- Bucket: `gateway_state`
- Keys:
  - `locks/<lane>/<task_id>`
  - `agent/<agent_id>/pulse`
  - `global/model-rotation`
  - `global/feature-flags/*`
- Lease/TTL semantics for locks + pulses.

### Rail 3 — Canonical Memory (memU)
- memU stores durable, queryable memory projection and rationale.
- Projector consumes `STATE_EVENTS` and idempotently upserts into memU.
- All writes include quality metadata:
  - `confidence`
  - `supersedes`
  - `expires`

## Core Services

### 1) Producer Hooks (all gateways)
Emit events on every state mutation:
- task claim/release/complete
- decision changed
- memory write/supersede
- health state transitions

### 2) Projector (durable consumer)
- Consumer: `STATE_PROJECTOR`
- Input: `STATE_EVENTS`
- Output:
  - memU durable records
  - optional materialized `state_snapshots`
- Idempotency key: `event_id`

### 3) Drift Detector
- Compares `last_seq_applied` per gateway vs stream sequence.
- Alerts on lag or mismatch.
- Auto-trigger replay from checkpoint.

## Failure Semantics
- If memU unavailable: queue projector writes and replay.
- If gateway offline: resume from stream sequence checkpoint.
- If conflicting updates: use `version` + lease owner checks; reject stale writers.

## Security Gate for Auto-Adopted Skills
Any discovered skill/integration must pass:
1. static policy scan (dangerous commands/exfiltration)
2. sandbox smoke test
3. canary rollout
4. reversible rollback path

## Acceptance Tests (P0)
1. Gateway A emits task event -> Gateway B observes within 2s.
2. Lock created in KV prevents duplicate task claim from second gateway.
3. memU projector applies event exactly once (idempotency test with duplicate event).
4. Offline gateway catches up via replay with no missing events.
5. Drift detector flags intentionally introduced mismatch.

## Rollout Order
1. Single primary JetStream endpoint (Railway).
2. Producer hooks in all normal run paths.
3. Projector + idempotent memU upsert.
4. KV lane-lock + pulse.
5. Drift detector + replay automation.
