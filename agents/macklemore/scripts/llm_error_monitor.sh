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

# Count LLM errors and rate_limit events using UTC-aware Python parser (fixes timezone offset bug)
read ERROR_COUNT RATE_LIMIT_COUNT TOP_ERRORS <<< $(python3 - <<PYEOF
import re, sys
from datetime import datetime, timezone, timedelta
from collections import Counter

logfile = "$LOGFILE"
window_min = $WINDOW_MINUTES
cutoff = datetime.now(timezone.utc) - timedelta(minutes=window_min)
error_pattern = re.compile(r'isError=true|Internal server error|overloaded_error|LLM error|rate_limit')
rate_limit_pattern = re.compile(r'auth profile failure.*rate_limit')
ts_pattern = re.compile(r'(\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}\.\d+([+-]\d{2}:\d{2}))')
provider_pattern = re.compile(r'provider=(\S+)')

error_count = 0
rate_limit_count = 0
providers = Counter()

try:
    with open(logfile) as f:
        for line in f:
            m = ts_pattern.match(line)
            if not m:
                continue
            try:
                ts = datetime.fromisoformat(m.group(1))
                if ts.astimezone(timezone.utc) < cutoff:
                    continue
            except Exception:
                continue
            if error_pattern.search(line):
                error_count += 1
                pm = provider_pattern.search(line)
                if pm:
                    providers[pm.group(1)] += 1
            if rate_limit_pattern.search(line):
                rate_limit_count += 1
except FileNotFoundError:
    pass

top = ' '.join(f'{p}({c})' for p, c in providers.most_common(3)) or 'none'
print(error_count, rate_limit_count, top)
PYEOF
)

echo "LLM Error Monitor — last ${WINDOW_MINUTES}m"
echo "  Errors: ${ERROR_COUNT} (threshold: ${ALERT_THRESHOLD})"
echo "  Rate limit fallbacks: ${RATE_LIMIT_COUNT}"
echo "  By provider: ${TOP_ERRORS:-none}"
echo "  Cutoff: ${CUTOFF} UTC"

# Load prior alert state to avoid repeat alerts (4hr cooldown + 2x count threshold)
ALERT_COOLDOWN_HOURS=4
SHOULD_ALERT=$(python3 - <<PYEOF
import json, os, sys
from datetime import datetime, timezone, timedelta

state_file = "$STATE_FILE"
error_count = int("$ERROR_COUNT")
threshold = int("$ALERT_THRESHOLD")
cooldown_hours = $ALERT_COOLDOWN_HOURS

if error_count <= threshold:
    print("below_threshold")
    sys.exit(0)

state = {}
if os.path.exists(state_file):
    try:
        with open(state_file) as f:
            state = json.load(f)
    except Exception:
        pass

last_alerted_count = state.get("last_alerted_count", 0)
last_alerted_ts = state.get("last_alerted_ts", "")

# Check cooldown window
in_cooldown = False
if last_alerted_ts:
    try:
        last_ts = datetime.fromisoformat(last_alerted_ts)
        age = datetime.now(timezone.utc) - last_ts
        if age < timedelta(hours=cooldown_hours):
            in_cooldown = True
    except Exception:
        pass

# Alert if: not in cooldown, OR count has doubled since last alert
if not in_cooldown or (last_alerted_count > 0 and error_count >= last_alerted_count * 2):
    print("alert")
else:
    print(f"suppressed (cooldown: {int(age.total_seconds()/3600)}h ago, count: {last_alerted_count}→{error_count})")
PYEOF
)

if [[ "$ERROR_COUNT" -gt "$ALERT_THRESHOLD" ]]; then
  echo "  ⚠️  ABOVE THRESHOLD"
  if [[ "$ALERT" == "true" ]] && [[ "$SHOULD_ALERT" == "alert" ]]; then
    ALERT_MSG="🚨 LLM Error Spike: ${ERROR_COUNT} errors in last ${WINDOW_MINUTES}m (threshold: ${ALERT_THRESHOLD}). Models: ${TOP_ERRORS:-unknown}. Check gateway.err.log."
    echo "  Sending alert: $ALERT_MSG"
    openclaw message send --channel telegram --target "7991290678" --message "$ALERT_MSG" 2>/dev/null || \
      echo "  ⚠️  Alert send failed (openclaw message unavailable)"
    # Save state with timestamp
    NOW_ISO=$(python3 -c "from datetime import datetime,timezone; print(datetime.now(timezone.utc).isoformat())")
    python3 -c "import json; json.dump({'last_alerted_count': ${ERROR_COUNT}, 'last_alerted_ts': '${NOW_ISO}', 'cutoff': '${CUTOFF}'}, open('$STATE_FILE','w'))"
  else
    echo "  Alert: ${SHOULD_ALERT}"
  fi
else
  echo "  ✅ Within normal range"
  python3 -c "import json; json.dump({'last_alerted_count': 0, 'last_alerted_ts': '', 'cutoff': '${CUTOFF}'}, open('$STATE_FILE','w'))" 2>/dev/null || true
fi

exit 0
