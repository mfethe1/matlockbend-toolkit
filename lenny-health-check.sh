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
# Try to get API key from openclaw secrets
KEY_FILE="$HOME/.openclaw/secrets/memu_api_key"
if [ -f "$KEY_FILE" ]; then
  API_KEY=$(cat "$KEY_FILE")
else
  API_KEY=""
fi

for endpoint in search search-text add; do
  if [ "$endpoint" == "add" ]; then
    BODY='{"content":"lenny health check test", "source": "lenny-qa", "agent": "lenny", "metadata": {"test":true}}'
  else
    BODY='{"query":"test","limit":1}'
  fi
  code=$(curl -s -X POST -H "Content-Type: application/json" -H "X-API-Key: $API_KEY" -d "$BODY" -o /dev/null -w "%{http_code}" "https://api-production-86f5.up.railway.app/api/v1/memu/$endpoint")
  echo "Endpoint /api/v1/memu/$endpoint: HTTP $code"
done

echo "Checking Cron Jobs for Errors..."
cron_errors=$(openclaw cron list --json | jq -r '.jobs[] | select(.state.consecutiveErrors > 0) | "\(.name) (\(.id)) - \(.state.consecutiveErrors) errors: \(.state.lastError)"' 2>/dev/null || echo "")

if [ -n "$cron_errors" ]; then
  echo "WARNING: The following cron jobs have consecutive errors:"
  echo "$cron_errors"
else
  echo "All cron jobs are healthy."
fi
