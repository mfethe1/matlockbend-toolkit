#!/bin/bash
# 1. Sync MD Files
python3 /home/michael-fethe/.openclaw/workspace/memu-oss/scripts/memu_md_sync.py

# 2. Health Check
HEALTH=$(curl -s -X GET "https://api-production-86f5.up.railway.app/api/v1/memu/health" -H "X-MemU-Key: memu_YTwYX33NfIWYU33B1ixyOGA_JajxPohd3ftPWH4pcCc")
echo "Health: $HEALTH"

# 3. Creative Research (delegated to sub-agent for synthesis)
echo "Triggering Memory System Evolution Research..."
