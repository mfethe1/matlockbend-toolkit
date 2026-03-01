#!/bin/bash
# Lenny's memory health checker script
log_file="/Users/mfethe/.openclaw/logs/gateway.err.log"
grep "embeddings rate limited" "$log_file" > /dev/null
if [ $? -eq 0 ]; then
    echo "ALERT: OpenAI embeddings quota exceeded. Memory sync is failing."
fi
