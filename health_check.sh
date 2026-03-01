#!/bin/bash
echo "[$(date)] Running OpenClaw Health Check..."

# Check Gateway
pm2 status openclaw-gateway > /dev/null 2>&1
if [ $? -eq 0 ]; then
  echo "✅ OpenClaw Gateway PM2 process is running."
else
  echo "⚠️ OpenClaw Gateway PM2 process not found or not running via pm2."
fi

# Check openclaw gateway
gateway_status=$(openclaw gateway status 2>/dev/null)
if echo "$gateway_status" | grep -q "running"; then
  echo "✅ OpenClaw Gateway is active."
else
  echo "⚠️ OpenClaw Gateway may be offline."
fi

echo "✅ Health check complete."
