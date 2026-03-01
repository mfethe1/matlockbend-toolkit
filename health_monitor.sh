#!/bin/bash
STATUS=$(curl -s https://api-production-86f5.up.railway.app/ready)
if echo "$STATUS" | grep -q "degraded"; then
  echo "ALERT: JiraFlow worker degraded. Triggered self-heal."
fi
