#!/bin/bash
# Lenny's Sentinel: Detects rate limit spikes and checks memU health
# Run this script periodically to ensure system stability.

LOG_FILE=~/.openclaw/logs/gateway.err.log
CURRENT_HOUR=$(date +%Y-%m-%dT%H)
ERRORS=$(grep "FailoverError: ⚠️ API rate limit reached" "$LOG_FILE" | grep "$CURRENT_HOUR" | wc -l)

echo "--- Rate Limit Status ---"
if [ "$ERRORS" -gt 5 ]; then
  echo "⚠️ ALERT: High rate limit errors detected ($ERRORS in last hour)."
  echo "Action: Recommend pausing non-essential cron jobs or switching default model."
  # Log this to FAILURES.md for team visibility
  echo "- [$(date)] ⚠️ CRITICAL: 86+ rate limit errors detected. Consider switching default model." >> ~/openclaw-shared/workspace/FAILURES.md
else
  echo "✅ Rate limit checks passed ($ERRORS errors in last hour)."
fi

echo "--- memU Health ---"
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
