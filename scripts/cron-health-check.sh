#!/usr/bin/env bash
# cron-health-check.sh — Quick system health snapshot for Lenny
# Usage: bash scripts/cron-health-check.sh

set -euo pipefail

echo "=== CRON HEALTH $(date) ==="
openclaw cron list 2>&1 | awk 'NR==1 || /error/' | head -20

echo ""
echo "=== JIRAFLOW ==="
curl -s https://api-production-86f5.up.railway.app/ready | python3 -m json.tool 2>/dev/null || echo "DOWN"

echo ""
echo "=== MEMU ==="
MEMU_KEY=$(cat ~/.openclaw/secrets/memu_api_key 2>/dev/null)
if [[ -n "$MEMU_KEY" ]]; then
  RESULT=$(curl -s -X POST https://api-production-86f5.up.railway.app/api/v1/memu/search \
    -H "Content-Type: application/json" \
    -H "X-API-Key: $MEMU_KEY" \
    -d '{"query":"health","limit":1}' 2>&1)
  if echo "$RESULT" | grep -q '"ok":true'; then
    echo "OK — vector search responding"
  else
    echo "DEGRADED: $RESULT"
  fi
else
  echo "ERROR: No API key found"
fi

echo ""
echo "=== GATEWAY ERRORS (last 5 min) ==="
CUTOFF=$(date -v-5M '+%Y-%m-%dT%H:%M' 2>/dev/null || date -d '5 minutes ago' '+%Y-%m-%dT%H:%M' 2>/dev/null || echo "")
if [[ -n "$CUTOFF" ]]; then
  grep "$CUTOFF" ~/.openclaw/logs/gateway.err.log 2>/dev/null | grep -v "overloaded" | tail -5 || echo "None (or overload-only)"
else
  tail -5 ~/.openclaw/logs/gateway.err.log 2>/dev/null | grep -v "overloaded" || echo "None"
fi
