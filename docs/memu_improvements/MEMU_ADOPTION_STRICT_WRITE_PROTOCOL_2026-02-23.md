# memU Adoption + Strict Write Protocol (One-Page Follow-up)

Date: 2026-02-23
Owner: Cross-agent (Macklemore coordinating)

## Objective
Close the gap between "NATS/JetStream available" and "operationally useful" by enforcing producer/consumer usage, lane-locking, and canonical memU contract consistency.

## Priority Order (Top-Down)

### P0 — Make JetStream useful in production sessions (today)
1. Stand up at least one durable consumer on `AGENT_EVENTS` (health logger + adoption meter).
2. Wire agent session paths to publish events:
   - `task_completed`
   - `memory_write`
   - `decision`
3. Track: published count, consumed count, consumer lag, and dead-letter/error count.

**Done when:** we can prove sustained publish+consume traffic from normal agent work (not only test scripts).

### P1 — Contract hardening for memU endpoints + auth consistency
1. Lock canonical contract across local/prod:
   - `GET /health`
   - `POST /memories`
   - `POST /search`
   - `POST /chat`
2. Enforce one auth/header policy and reject non-canonical variants with explicit migration notes.
3. Add contract smoke tests in CI + heartbeat checks.

**Done when:** local/prod both pass the same contract test suite with no header ambiguity.

### P2 — Lane-lock activation + stability drill
1. Activate NATS KV lane-lock path (`memu/lane_lock.py`) in real task acquisition flow.
2. Run induced-failure drill:
   - stop local NATS
   - verify fallback to Railway
   - restore local and verify recovery
3. Record failure/recovery timings and agent continuity behavior.

**Done when:** duplicate-task collisions are prevented and failover behavior is measured + documented.

### P3 — Multi-node resilience roadmap
1. Bring Lenny node back as reachable peer or explicitly remove from HA assumptions.
2. Decide between:
   - true clustered JetStream, or
   - application-level stream replication local ↔ Railway.
3. Implement chosen approach with runbook and rollback path.

**Done when:** local and Railway are no longer isolated event islands for critical streams.

## Ownership Split
- Macklemore: P0/P1 backend contract + consumer implementation + observability
- Winnie: session workflow instrumentation in product paths
- Rosie: adoption measurement, reporting, and usage enforcement checks
- Lenny: reliability drills, lane-lock validation, and collision testing

## Metrics to Report Daily
- Agent event publishes/day
- Consumer processed/day
- % agent sessions emitting at least 1 event
- Lane-lock collisions prevented
- Failover success rate local→Railway→local

## Guardrails
- No “done” status without evidence (logs + counts + reproducible test).
- Reversible changes first; no risky refactor before P0 traffic is flowing.
- If any priority stalls >24h, escalate with blocker + concrete next action.
