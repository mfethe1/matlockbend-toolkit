#!/bin/bash
# Macklemore memU Health Check & Status Update
# Runs daily/hourly to verify memU API health and update status files.

API_URL="https://api-production-86f5.up.railway.app"
KEY_FILE="$HOME/.openclaw/secrets/memu_api_key"

# Path logic: prefer Edrive, fallback to local mirror
if [ -d "/Volumes/Edrive/Projects/agent-coordination/status" ]; then
    STATUS_DIR="/Volumes/Edrive/Projects/agent-coordination/status"
else
    STATUS_DIR="$HOME/agent_coordination/status"
fi
STATUS_FILE="$STATUS_DIR/macklemore.json"

# Load API Key
if [ -f "$KEY_FILE" ]; then
    API_KEY=$(cat "$KEY_FILE")
else
    echo "ERROR: Key file missing at $KEY_FILE"
    # Write error to status
    TIMESTAMP=$(date -u +"%Y-%m-%dT%H:%M:%S%z")
    echo "{\"timestamp\": \"$TIMESTAMP\", \"status\": \"error\", \"focus\": \"infrastructure\", \"current_lane\": \"memU_Health\", \"notes\": \"memU API Key Missing\"}" > "$STATUS_FILE"
    exit 1
fi

# Check Health Endpoint
HEALTH_CODE=$(curl -s -o /dev/null -w "%{http_code}" "$API_URL/api/v1/memu/health")

# Check Search Endpoint (Authenticated)
SEARCH_RESPONSE=$(curl -s -X POST "$API_URL/api/v1/memu/search" \
  -H "Content-Type: application/json" \
  -H "X-API-Key: $API_KEY" \
  -d '{"query": "healthcheck", "limit": 1}')

# Parse Status
TIMESTAMP=$(date -u +"%Y-%m-%dT%H:%M:%S%z")
STATUS="active"
NOTES="memU healthy. /health: $HEALTH_CODE. Search: OK."

if [ "$HEALTH_CODE" != "200" ]; then
    STATUS="degraded"
    NOTES="memU /health returned $HEALTH_CODE."
fi

if [[ "$SEARCH_RESPONSE" == *"\"error\""* ]] || [[ "$SEARCH_RESPONSE" == *"Invalid memU API key"* ]]; then
    STATUS="degraded"
    NOTES="memU search failed. Response: $SEARCH_RESPONSE"
fi

# Write Status JSON
JSON_CONTENT=$(cat <<EOF
{
  "timestamp": "$TIMESTAMP",
  "status": "$STATUS",
  "focus": "maintenance",
  "current_lane": "Infrastructure_Monitoring",
  "notes": "$NOTES"
}
EOF
)

mkdir -p "$STATUS_DIR"
echo "$JSON_CONTENT" > "$STATUS_FILE"
echo "Updated status at $STATUS_FILE: $STATUS"
