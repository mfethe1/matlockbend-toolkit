#!/bin/bash
# Check if memU is responsive and API key is valid
# Usage: ./check_memu.sh

# Load API key from secrets if not in env
if [ -z "$JIRAFLOW_API_KEY" ]; then
  if [ -f ~/.openclaw/secrets/memu_api_key ]; then
    JIRAFLOW_API_KEY=$(cat ~/.openclaw/secrets/memu_api_key)
  else
    echo "❌ Error: JIRAFLOW_API_KEY not found in env or secrets."
    exit 1
  fi
fi

# Test search-text endpoint
RESPONSE=$(curl -s -X POST -H "Content-Type: application/json" -H "X-API-Key: $JIRAFLOW_API_KEY" -d '{"query":"test","limit":1}' https://api-production-86f5.up.railway.app/api/v1/memu/search-text)

# Check for success
if echo "$RESPONSE" | grep -q '"ok":true'; then
  echo "✅ memU API is healthy and accessible."
  exit 0
else
  echo "❌ memU API check failed."
  echo "Response: $RESPONSE"
  exit 1
fi
