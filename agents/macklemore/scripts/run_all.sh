#!/bin/bash
echo "=== Macklemore Hourly Self-Heal ==="
echo "[1] Checking local memU health..."
curl -s --max-time 2 http://localhost:8000/health || echo "FAILED"
echo -e "\n[2] Checking Railway memU health..."
RAILWAY_RES=$(curl -s --max-time 5 https://api-production-86f5.up.railway.app/api/v1/memu/health)
if echo "$RAILWAY_RES" | grep -q '"ok":true'; then
  echo "SUCCESS: $RAILWAY_RES"
else
  echo "FAILED or unexpected response: $RAILWAY_RES"
fi
echo -e "\n[3] Checking Gateway Logs for Errors..."
tail -n 10 ~/.openclaw/logs/gateway.err.log | grep -i "error" || echo "No recent errors found."
echo -e "\n[4] Checking Gateway for Rate Limits..."
tail -n 50 ~/.openclaw/logs/gateway.err.log | grep -i "rate limit" | wc -l | awk '{if($1>0) print $1 " rate limit errors in last 50 lines"; else print "No rate limits detected."}'
echo -e "\n=== Self-Heal Complete ==="
