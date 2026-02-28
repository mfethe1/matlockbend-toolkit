#!/bin/bash
# Lenny's Health Check Script
echo "Checking JiraFlow backend..."
status=$(curl -s "https://api-production-86f5.up.railway.app/ready" | grep -o '"status":"ready"')
if [ -z "$status" ]; then
  echo "JiraFlow is degraded!"
else
  echo "JiraFlow is healthy."
fi
echo "Checking memU endpoints..."
for endpoint in search search-text add; do
  code=$(curl -s -o /dev/null -w "%{http_code}" "https://api-production-86f5.up.railway.app/api/v1/memu/$endpoint")
  echo "Endpoint /api/v1/memu/$endpoint: HTTP $code"
done
