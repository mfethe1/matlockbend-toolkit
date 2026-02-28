#!/bin/bash

# Configuration
EDRIVE_MOUNT="/Volumes/Edrive"
EDRIVE_FILE="$EDRIVE_MOUNT/Projects/agent-coordination/BACKLOG.md"
LOCAL_FILE="$HOME/agent_coordination/BACKLOG.md"
MEMU_KEY_FILE="$HOME/.openclaw/secrets/memu_api_key"
MEMU_URL="https://api-production-86f5.up.railway.app/api/v1/memu/search-text"
GATEWAY_LOG="$HOME/.openclaw/logs/gateway.err.log"

echo "=== MACKLEMORE HEALTH CHECK ==="
echo "Time: $(date)"

# 1. Edrive Check
echo -n "Checking Edrive... "
if [ -f "$EDRIVE_FILE" ]; then
    echo "✅ MOUNTED ($EDRIVE_MOUNT)"
elif [ -f "$LOCAL_FILE" ]; then
    echo "⚠️ USING LOCAL FALLBACK ($LOCAL_FILE)"
else
    echo "❌ CRITICAL: NO COORDINATION ROOT FOUND!"
fi

# 2. memU Check
echo -n "Checking memU... "
if [ -f "$MEMU_KEY_FILE" ]; then
    KEY=$(cat "$MEMU_KEY_FILE")
    RESPONSE=$(curl -s -o /dev/null -w "%{http_code}" -X POST -H "Content-Type: application/json" -H "X-API-Key: $KEY" -d '{"query":"ping"}' "$MEMU_URL")
    if [ "$RESPONSE" -eq 200 ]; then
        echo "✅ ONLINE (200)"
    else
        echo "❌ FAILED (HTTP $RESPONSE)"
    fi
else
    echo "❌ KEY MISSING ($MEMU_KEY_FILE)"
fi

# 3. Gateway Log Check (Last 5 mins)
echo -n "Checking Gateway Errors (last 5m)... "
RECENT_ERRORS=$(find "$GATEWAY_LOG" -mmin -5 2>/dev/null)
if [ -z "$RECENT_ERRORS" ]; then
    echo "✅ NO RECENT LOG ACTIVITY"
else
    ERROR_COUNT=$(tail -n 100 "$GATEWAY_LOG" | grep -i "error" | wc -l)
    if [ "$ERROR_COUNT" -gt 0 ]; then
        echo "⚠️ $ERROR_COUNT ERRORS FOUND"
        tail -n 3 "$GATEWAY_LOG" | sed 's/^/  /'
    else
        echo "✅ CLEAN"
    fi
fi

# 4. Disk Space
echo -n "Checking Disk Space... "
df -h / | tail -1 | awk '{print $5 " used"}'

echo "=== END CHECK ==="
