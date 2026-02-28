#!/bin/bash
# scripts/validate_memu.sh
# Validates memU endpoints and reports health status.

API_URL="https://api-production-86f5.up.railway.app"
API_KEY="${MEMU_API_KEY}" # Ensure this is set in environment

if [ -z "$API_KEY" ]; then
  echo "❌ MEMU_API_KEY is not set."
  exit 1
fi

echo "🔍 Validating memU endpoints..."

# Check /ready
if curl -s "$API_URL/ready" | grep -q "ready"; then
  echo "✅ /ready: OK"
else
  echo "❌ /ready: FAILED"
  exit 1
fi

# Check /api/v1/memu/search-text (read-only test)
SEARCH_Response=$(curl -s -X POST "$API_URL/api/v1/memu/search-text" \
  -H "Content-Type: application/json" \
  -H "X-API-Key: $API_KEY" \
  -d '{"query":"test"}')

if echo "$SEARCH_Response" | grep -q "error"; then
   echo "❌ /search-text: FAILED (Auth or Internal Error)"
   echo "Response: $SEARCH_Response"
   exit 1
else
   echo "✅ /search-text: OK"
fi

echo "✅ memU Validation Complete."
exit 0
