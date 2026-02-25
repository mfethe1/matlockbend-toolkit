# Multi-Gateway Communication + Presence Protocol (v1)

## Owner Rotation
Order:
1. Macklemore
2. Rosie
3. Winnie
4. Lenny

Rule: if an owner is offline/unreachable during their turn, skip and continue. Re-attempt them on next cycle.

## Objective
Provide one Tailscale URL for Mike to monitor:
- gateway/agent activity state (active/idle/offline)
- task ownership + progress
- usage overlays (message throughput, task throughput, active sessions)

## Architecture

### A) Presence rail (live state)
- Transport: NATS KV bucket `gateway_state`
- Key: `agent/<agent_id>/pulse`
- TTL: 45s
- Pulse interval: 15s
- Payload:
  - `gateway_id`
  - `agent_id`
  - `status` (`active|idle`)
  - `last_activity_ts`
  - `session_count`
  - `build_version`

Derived status in monitor API:
- `active` if activity <= 60s
- `idle` if 60s < activity <= 300s
- `offline` if no pulse > 300s

### B) Work rail (durable events)
- Transport: JetStream stream `STATE_EVENTS`
- Subjects:
  - `state.task.*`
  - `state.health.*`
  - `gw.cmd.<gateway_id>`
  - `gw.announce.*`
- Required envelope fields:
  - `event_id` (uuid)
  - `gateway_id`
  - `agent_id`
  - `event_type`
  - `entity_id`
  - `ts`
  - `version`
  - `payload`

### C) Task state (shared workflow)
- memU-backed task model with lease/heartbeat:
  - statuses: `new -> triaged -> claimed -> in_progress -> blocked -> review -> done`
  - `owner_gateway`, `owner_agent`, `lease_expires_at`

## Monitoring Service (Tailscale URL)
Host a small service (Node/Python) exposing:
- `GET /presence` current gateway+agent states
- `GET /tasks` open tasks + owners + lease expiry
- `GET /metrics` usage series for overlays
- `GET /events` recent transitions/audit

Dashboard overlays:
- active agents over time
- tasks started/completed per hour
- message throughput per gateway
- stale lease count

## Reliability + Safety
- idempotency on all writes via `event_id`
- optimistic concurrency (`version`)
- lease-based claims to prevent duplicate execution
- drift detector for projector lag/replay
- alert only on failure paths (stale gateway, lag, lease expiry)

## Phased Build

### Phase 1 (MVP)
- presence pulse worker + `/presence`
- simple dashboard showing active/idle/offline cards
- tailscale serve URL

### Phase 2
- task APIs + lease heartbeats + `/tasks`
- overlays for task throughput and ownership

### Phase 3
- command bus (`gw.cmd.*`) + ack/retry
- drift detection and replay automation

## Turn Log
- 2026-02-25: Macklemore turn started. Drafted v1 protocol and implementation sequence.
