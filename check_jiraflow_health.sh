#!/bin/bash
# Check JiraFlow API Health
echo "Checking JiraFlow API health..."
resp=$(curl -s https://api-production-86f5.up.railway.app/api/v1/memu/health)
if echo "$resp" | grep -q '"ok":true'; then
    echo "JiraFlow / memU API is HEALTHY."
else
    echo "JiraFlow / memU API is DOWN or UNHEALTHY: $resp"
fi
