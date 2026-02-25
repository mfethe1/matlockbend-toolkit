#!/bin/bash
# Mint a scoped Cloudflare DNS Edit token
# Usage: ./mint_dns_token.sh <zone_id> <name_suffix>

ZONE_ID=$1
SUFFIX=${2:-"Auto-Gen"}
CREATOR_TOKEN="${CLOUDFLARE_CREATOR_TOKEN:-bnps0BV83hP4yFkbgkrvGKdFubYJHxoOkdXyvoLr}"

if [ -z "$ZONE_ID" ]; then
  echo "Usage: $0 <zone_id> [name_suffix]"
  exit 1
fi

# Hardcoded Permission IDs (from Cloudflare API docs/introspection)
# DNS Write: 4755a26eedb94da69e1066d98aa820be
# Zone Read: c8fed203ed3043cba015a93ad1616f1f

curl -s -X POST "https://api.cloudflare.com/client/v4/user/tokens" \
-H "Authorization: Bearer $CREATOR_TOKEN" \
-H "Content-Type: application/json" \
-d '{
  "name": "Agent-DNS-Edit-'"$SUFFIX"'",
  "policies": [
    {
      "effect": "allow",
      "resources": {
        "com.cloudflare.api.account.zone.'$ZONE_ID'": "*"
      },
      "permission_groups": [
        {"id": "4755a26eedb94da69e1066d98aa820be", "name": "DNS Write"},
        {"id": "c8fed203ed3043cba015a93ad1616f1f", "name": "Zone Read"}
      ]
    }
  ]
}'
