#!/bin/bash
# Quick helper: get Michael's current BG from Dexcom API
# Usage: bash health/dexcom/get-current-bg.sh
# All agents can use this.

CONFIG="$HOME/.openclaw/secrets/dexcom.json"
TOKENS="$HOME/.openclaw/secrets/dexcom_token.json"

CLIENT_ID=$(python3 -c "import json; print(json.load(open('$CONFIG'))['client_id'])")
CLIENT_SECRET=$(python3 -c "import json; print(json.load(open('$CONFIG'))['client_secret'])")
ACCESS_TOKEN=$(python3 -c "import json; print(json.load(open('$TOKENS'))['access_token'])")
REFRESH_TOKEN=$(python3 -c "import json; print(json.load(open('$TOKENS'))['refresh_token'])")

# Try current token
END=$(date -u +%Y-%m-%dT%H:%M:%S)
START=$(date -u -v-3H +%Y-%m-%dT%H:%M:%S 2>/dev/null || date -u -d '3 hours ago' +%Y-%m-%dT%H:%M:%S)

RESP=$(curl -s -w "\n%{http_code}" "https://api.dexcom.com/v3/users/self/egvs?startDate=${START}&endDate=${END}" \
  -H "Authorization: Bearer ${ACCESS_TOKEN}")
HTTP_CODE=$(echo "$RESP" | tail -1)
BODY=$(echo "$RESP" | sed '$d')

# If 401, refresh token
if [ "$HTTP_CODE" = "401" ]; then
  echo "Refreshing token..." >&2
  NEW_TOKENS=$(curl -s -X POST https://api.dexcom.com/v2/oauth2/token \
    -H "Content-Type: application/x-www-form-urlencoded" \
    -d "client_id=${CLIENT_ID}&client_secret=${CLIENT_SECRET}&refresh_token=${REFRESH_TOKEN}&grant_type=refresh_token&redirect_uri=http://localhost:8080/callback")
  
  echo "$NEW_TOKENS" > "$TOKENS"
  ACCESS_TOKEN=$(echo "$NEW_TOKENS" | python3 -c "import json,sys; print(json.load(sys.stdin)['access_token'])")
  
  BODY=$(curl -s "https://api.dexcom.com/v3/users/self/egvs?startDate=${START}&endDate=${END}" \
    -H "Authorization: Bearer ${ACCESS_TOKEN}")
fi

# Parse latest reading
echo "$BODY" | python3 -c "
import json, sys
d = json.load(sys.stdin)
records = d.get('records', [])
if not records:
    print('No recent readings')
    sys.exit(0)
r = records[0]
print(f\"BG: {r['value']} mg/dL | Trend: {r['trend']} | Rate: {r.get('trendRate', '?')} mg/dL/min | Time: {r['displayTime']}\")
"
