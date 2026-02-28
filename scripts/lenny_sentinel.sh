#!/bin/bash
# Check if /Volumes/Edrive exists. If not, use local paths.
if [ -d "/Volumes/Edrive/Projects/agent-coordination" ]; then
    FAILURES_FILE="/Volumes/Edrive/Projects/agent-coordination/FAILURES.md"
else
    FAILURES_FILE=~/.openclaw/workspace/FAILURES.md
fi

# Sentinel logic from previous step
LOG_FILE=~/.openclaw/logs/gateway.err.log
CURRENT_HOUR=$(date +%Y-%m-%dT%H)
ERRORS=$(grep "FailoverError: ⚠️ API rate limit reached" "$LOG_FILE" | grep "$CURRENT_HOUR" | wc -l)

echo "--- Rate Limit Status ---"
if [ "$ERRORS" -gt 5 ]; then
  echo "⚠️ ALERT: High rate limit errors detected ($ERRORS in last hour)."
  echo "- [$(date)] ⚠️ CRITICAL: $ERRORS rate limit errors detected. Consider switching default model." >> "$FAILURES_FILE"
else
  echo "✅ Rate limit checks passed ($ERRORS errors in last hour)."
fi

# memU Health Check
KEY_FILE=~/.openclaw/secrets/memu_api_key
if [ -f "$KEY_FILE" ]; then
    KEY=$(cat "$KEY_FILE" | tr -d '[:space:]')
    RESP=$(curl -s -X POST -H "Content-Type: application/json" -H "X-API-Key: $KEY" -d '{"text":"healthcheck", "query":"sentinel"}' https://api-production-86f5.up.railway.app/api/v1/memu/search-text)

    if echo "$RESP" | grep -q '"ok":true'; then
        echo "✅ memU is HEALTHY."
    else
        echo "❌ memU is UNHEALTHY: $RESP"
    fi
else
    echo "❌ memU key file missing at $KEY_FILE"
fi
