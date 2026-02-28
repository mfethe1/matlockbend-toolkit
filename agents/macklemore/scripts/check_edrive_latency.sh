#!/bin/bash
# Checks Edrive latency and remounts/alerts if slow
LOGfile="/Users/mfethe/.openclaw/logs/edrive_health.log"
THRESHOLD_MS=2000

start_ts=$(date +%s%N)
ls -ld /Volumes/Edrive > /dev/null 2>&1
res=$?
end_ts=$(date +%s%N)

duration_ns=$((end_ts - start_ts))
duration_ms=$((duration_ns / 1000000))

if [ $res -ne 0 ]; then
    echo "$(date): ERROR Edrive unmounted/unreachable" >> "$LOGfile"
    # Attempt remount logic here if available (e.g., calling a specific command)
    # For now, just log and exit non-zero
    exit 1
fi

if [ $duration_ms -gt $THRESHOLD_MS ]; then
    echo "$(date): WARNING Edrive latency high: ${duration_ms}ms" >> "$LOGfile"
    # Consider triggering an alert via message tool if integrated
    exit 2
fi

echo "$(date): OK Edrive latency: ${duration_ms}ms" >> "$LOGfile"
exit 0
