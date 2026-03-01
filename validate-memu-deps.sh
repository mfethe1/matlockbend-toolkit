#!/bin/bash
echo "Verifying JiraFlow Readiness..."
curl -s https://api-production-86f5.up.railway.app/ready
echo -e "\nChecking Gateway logs for 429 quota errors..."
grep -c "insufficient_quota" ~/.openclaw/logs/gateway.err.log || true
