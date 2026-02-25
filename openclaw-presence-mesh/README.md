# openclaw-presence-mesh

Private multi-gateway presence + task monitor for OpenClaw.

## Scope
- Live gateway/agent presence (`active`, `idle`, `offline`)
- Shared task visibility across gateways
- Usage overlays (throughput, active sessions, task completions)
- Single private Tailscale URL for monitoring

## Services
- `services/pulse-worker`: emits heartbeat pulses every 15s
- `services/presence-api`: serves `/presence`, `/tasks`, `/metrics`, `/events`
- `dashboard`: lightweight web UI with overlay charts

## Presence Rules
- `active`: activity <= 60s
- `idle`: 60s < activity <= 300s
- `offline`: no pulse > 300s

## Rotation
Work order: Macklemore -> Rosie -> Winnie -> Lenny (skip offline, continue cycle).

## Initial Plan
1. Phase 1: pulse worker + `/presence` + status cards
2. Phase 2: task rail + `/tasks` + ownership view
3. Phase 3: metrics overlays + command bus + replay/drift checks
