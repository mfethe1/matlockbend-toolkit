#!/bin/bash
# OAuth Token Health Check - detects expired/failing OAuth providers
LOG_FILE="/Users/mfethe/.openclaw/logs/gateway.err.log"
FLAG_FILE="/Users/mfethe/openclaw-shared/workspace/agents/macklemore/oauth_alerts.json"

python3 - "$LOG_FILE" "$FLAG_FILE" << 'PYEOF'
import json, sys, re
from collections import defaultdict
from datetime import datetime

log_file = sys.argv[1]
flag_file = sys.argv[2]

try:
    with open(log_file) as f:
        lines = f.readlines()[-500:]
except:
    result = {"status": "ok", "alerts": [], "checked_at": datetime.utcnow().isoformat()+"Z"}
    json.dump(result, open(flag_file, 'w'))
    print(json.dumps(result))
    sys.exit(0)

counts = defaultdict(int)
for line in lines:
    m = re.search(r'OAuth token refresh failed for ([^:]+):', line)
    if m:
        counts[m.group(1).strip()] += 1

alerts = []
for provider, count in counts.items():
    if count > 5:
        alerts.append({"provider": provider, "failure_count": count, "action": "re-auth required"})

status = "degraded" if alerts else "ok"
result = {"status": status, "checked_at": datetime.utcnow().isoformat()+"Z", "alerts": alerts}
json.dump(result, open(flag_file, 'w'), indent=2)
print(json.dumps(result, indent=2))
PYEOF

# Dedup: only alert once per day per provider
ALERT_FLAG="/Users/mfethe/openclaw-shared/workspace/agents/macklemore/oauth_alert_sent.flag"
TODAY=$(date +%Y-%m-%d)
LAST_ALERT=$(cat "$ALERT_FLAG" 2>/dev/null || echo "")
