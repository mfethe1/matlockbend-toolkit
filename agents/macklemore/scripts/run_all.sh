#!/bin/bash
echo "=== Macklemore Hourly Self-Heal ==="
echo "[1] Checking local memU health..."
curl -s --max-time 2 http://localhost:8000/health || echo "FAILED"
echo -e "\n[2] Checking Railway memU health..."
curl -s --max-time 2 https://api-production-86f5.up.railway.app/health || echo "FAILED"
echo -e "\n[3] Checking Gateway Logs for Errors..."
tail -n 10 ~/.openclaw/logs/gateway.err.log | grep -i "error" || echo "No recent errors found."
echo -e "\n=== Self-Heal Complete ==="
