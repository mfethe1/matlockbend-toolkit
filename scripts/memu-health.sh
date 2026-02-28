#!/bin/bash
# memu-health.sh - Check health of memU API

set -e

MEMU_KEY=$(cat ~/.openclaw/secrets/memu_api_key)
API_URL="https://api-production-86f5.up.railway.app/api/v1/memu"

echo "Checking memU health..."

# 1. Search (Query)
echo "Testing Search..."
SEARCH_RES=$(curl -s -X POST "$API_URL/search" \
  -H "Content-Type: application/json" \
  -H "X-API-Key: $MEMU_KEY" \
  -d '{"query":"test","limit":1}')

if echo "$SEARCH_RES" | grep -q '"ok":true'; then
  echo "✅ Search OK"
else
  echo "❌ Search FAILED: $SEARCH_RES"
  exit 1
fi

# 2. Add (Text - disabled for now to avoid pollution, just checking endpoint exists/auth)
# Just verify search works means auth works.

# 3. Check worker status via main API health
echo "Checking Worker Status..."
WORKER_RES=$(curl -s "https://api-production-86f5.up.railway.app/ready")

if echo "$WORKER_RES" | grep -q '"worker":"healthy"'; then
  echo "✅ Worker Healthy"
elif echo "$WORKER_RES" | grep -q '"worker":"degraded"'; then
  echo "⚠️ Worker Degraded (jobs may be slow)"
else
  echo "❌ Worker Failed: $WORKER_RES"
fi

echo "All checks complete."
exit 0
