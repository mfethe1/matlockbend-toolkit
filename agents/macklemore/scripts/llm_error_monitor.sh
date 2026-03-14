#!/usr/bin/env bash
# llm_error_monitor.sh — Detect Anthropic/LLM error spikes in gateway logs
# Fires Telegram alert if >3 errors in the last 60 minutes
# Usage: bash llm_error_monitor.sh [--alert] [--window-minutes 60]

set -euo pipefail

LOGFILE="${HOME}/.openclaw/logs/gateway.err.log"
WINDOW_MINUTES=60
ALERT_THRESHOLD=3
ALERT=false
STATE_FILE="${HOME}/.openclaw/workspace/llm_error_monitor_state.json"

while [[ $# -gt 0 ]]; do
  case "$1" in
    --alert) ALERT=true ;;
    --window-minutes) WINDOW_MINUTES="$2"; shift ;;
    --threshold) ALERT_THRESHOLD="$2"; shift ;;
  esac
  shift
done

if [[ ! -f "$LOGFILE" ]]; then
  echo "SKIP: log file not found at $LOGFILE"
  exit 0
fi

# Get cutoff time in UTC
CUTOFF=$(python3 -c "
from datetime import datetime, timedelta, timezone
cutoff = datetime.now(timezone.utc) - timedelta(minutes=${WINDOW_MINUTES})
print(cutoff.strftime('%Y-%m-%dT%H:%M'))
")

# Count LLM errors in window (grep exits 1 if no match — use || true)
ERROR_COUNT=$(grep -E "isError=true|Internal server error|overloaded|LLM error" "$LOGFILE" 2>/dev/null | \
  awk -v cutoff="$CUTOFF" '$0 >= cutoff' | wc -l | tr -d ' ' || echo 0)

# Get breakdown by model
TOP_ERRORS=$(grep "isError=true" "$LOGFILE" 2>/dev/null | \
  awk -v cutoff="$CUTOFF" '$0 >= cutoff' | \
  grep -oE 'model=[^ ]+' | sort | uniq -c | sort -rn | head -3 | \
  awk '{print $2 "(" $1 ")"}' | tr '\n' ' ' || echo "")

echo "LLM Error Monitor — last ${WINDOW_MINUTES}m"
echo "  Errors: ${ERROR_COUNT} (threshold: ${ALERT_THRESHOLD})"
echo "  By model: ${TOP_ERRORS:-none}"
echo "  Cutoff: ${CUTOFF} UTC"

# Load prior alert state to avoid repeat alerts
LAST_ALERTED=0
if [[ -f "$STATE_FILE" ]]; then
  LAST_ALERTED=$(python3 -c "import json; d=json.load(open('$STATE_FILE')); print(d.get('last_alerted_count',0))" 2>/dev/null || echo 0)
fi

if [[ "$ERROR_COUNT" -gt "$ALERT_THRESHOLD" ]]; then
  echo "  ⚠️  ABOVE THRESHOLD"
  if [[ "$ALERT" == "true" ]] && [[ "$ERROR_COUNT" -gt "$LAST_ALERTED" ]]; then
    ALERT_MSG="🚨 LLM Error Spike: ${ERROR_COUNT} errors in last ${WINDOW_MINUTES}m (threshold: ${ALERT_THRESHOLD}). Models: ${TOP_ERRORS:-unknown}. Check gateway.err.log."
    echo "  Sending alert: $ALERT_MSG"
    # Actually send via openclaw message tool
    openclaw message send --channel telegram --message "$ALERT_MSG" 2>/dev/null || \
      echo "  ⚠️  Alert send failed (openclaw message unavailable)"
    # Save state
    python3 -c "import json; json.dump({'last_alerted_count': ${ERROR_COUNT}, 'cutoff': '${CUTOFF}'}, open('$STATE_FILE','w'))"
  fi
else
  echo "  ✅ Within normal range"
  # Reset state if below threshold
  python3 -c "import json; json.dump({'last_alerted_count': 0, 'cutoff': '${CUTOFF}'}, open('$STATE_FILE','w'))" 2>/dev/null || true
fi

exit 0
