#!/bin/bash
echo "Testing memU endpoints..."
HEALTH=$(curl -s https://api-production-86f5.up.railway.app/ready | grep -o '"database":"healthy"')
if [ -z "$HEALTH" ]; then
  echo "memU backend is degraded or down."
else
  echo "memU backend database is healthy."
fi
