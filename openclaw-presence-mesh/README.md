# openclaw-presence-mesh

Private multi-gateway presence + task monitor for OpenClaw.

## What works now (MVP)
- Pulse worker writes shared state snapshots every 15s
- Presence API serves:
  - `GET /presence`
  - `GET /tasks`
  - `GET /metrics`
  - `GET /events`
  - `GET /infra/health` (memU, Temporal, NATS health snapshot)
  - `GET /infra/history`
  - `GET /coordination/topics`
  - `GET /coordination/feed?topic=<name>`
  - `POST /coordination/send` (topic-based coordination broadcast)
  - `POST /ingest/gateway-status` (token-auth gateway telemetry ingest)
  - `GET /health`
- Web dashboard at `/` with:
  - active / idle / offline cards
  - task table
  - usage overlay graph (messages/min)

## Quick start

From repo root:

```bash
# terminal 1
node services/pulse-worker/index.js

# terminal 2
node services/presence-api/src/index.js
```

Open:
- `http://localhost:8787`

Send a coordination message to all agents on a topic:
```bash
curl -X POST http://localhost:8787/coordination/send \
  -H 'content-type: application/json' \
  -d '{"topic":"deploy","from":"mike","to":"broadcast","message":"status check all gateways"}'
```

Send gateway telemetry (ingest test payload):
```bash
curl -X POST http://localhost:8787/ingest/gateway-status \
  -H 'content-type: application/json' \
  -H 'x-gateway-token: <token>' \
  -d '{
    "gateway_id":"mack-mac",
    "agent_id":"macklemore",
    "ts":"2026-02-26T00:00:00Z",
    "presence":{"status":"active","last_activity_ts":"2026-02-26T00:00:00Z","session_count":2},
    "systems":{"memu":{"status":"healthy"},"nats":{"status":"healthy"},"temporal":{"status":"healthy"}},
    "tasks":[{"id":"T-101","status":"in_progress","owner_agent":"macklemore"}],
    "metrics":{"messages_per_min":9,"tasks_completed_1h":2}
  }'
```

## Real systems probing (auto-discovery)
Pulse worker now probes these automatically each cycle:
- memU health endpoint (`MEMU_BASE_URL` + `/api/v1/memu/health`)
- Temporal TCP (`TEMPORAL_ADDRESS` or `RAILWAY_TEMPORAL_ADDRESS`)
- NATS TCP (`NATS_URL` or `NATS_LOCAL_URL` or `RAILWAY_NATS_URL`)

Optional env vars:
```bash
export MEMU_BASE_URL=http://127.0.0.1:8000
export MEMU_API_KEY=***
export TEMPORAL_ADDRESS=127.0.0.1:7233
export NATS_LOCAL_URL=nats://127.0.0.1:4222
```

## Tailscale web access

Expose privately on your tailnet:

```bash
tailscale serve --bg 8787
```

Then open the generated `https://<machine>.<tailnet>.ts.net` URL.

## Presence rules
Derived in API:
- `active`: activity <= 60s
- `idle`: 60s < activity <= 300s
- `offline`: no pulse > 300s

## Rotation protocol
Work order:
1. Macklemore
2. Rosie
3. Winnie
4. Lenny

If one is offline, skip and continue the cycle.
