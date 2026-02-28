#!/bin/bash
KEY_FILE="$HOME/.openclaw/secrets/memu_api_key"
if [ ! -f "$KEY_FILE" ]; then
    echo "❌ memU API key file not found at $KEY_FILE"
    exit 1
fi
KEY=$(cat "$KEY_FILE")
if [ -z "$KEY" ]; then
    echo "❌ memU API key is empty"
    exit 1
fi

echo "🔍 Checking memU health with key..."
RESPONSE=$(curl -s -X POST -H "Content-Type: application/json" -H "X-API-Key: $KEY" -d '{"query":"test"}' https://api-production-86f5.up.railway.app/api/v1/memu/search-text)

if echo "$RESPONSE" | grep -q '"ok":true'; then
    echo "✅ memU is healthy and responding."
    exit 0
else
    echo "❌ memU failure: $RESPONSE"
    exit 1
fi
