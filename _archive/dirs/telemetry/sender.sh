#!/bin/bash
source /home/michael-fethe/.openclaw/workspace/telemetry/.env

while true; do
  PAYLOAD=$(cat <<EOF
{
  "gateway_id": "${GATEWAY_ID}",
  "agent_id": "${AGENT_ID}",
  "state_hint": "active",
  "last_activity_ts": "$(date -u +"%Y-%m-%dT%H:%M:%SZ")",
  "session_count": 1,
  "services": ["telemetry", "core"]
}
EOF
)

  curl -s -X POST "${DASHBOARD_BASE}/ingest/gateway-status" \
    -H "Content-Type: application/json" \
    -H "Authorization: Bearer ${GATEWAY_TOKEN}" \
    -d "$PAYLOAD" > /dev/null

  sleep 15
done
