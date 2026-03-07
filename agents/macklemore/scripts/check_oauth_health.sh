#!/bin/bash
# OAuth Token Health Check - detects expired/expiring OAuth tokens and log-based failures
# Checks both auth-profiles.json (expiry timestamps) and gateway logs (runtime failures)
# Sends Telegram alert once per day per provider

LOG_FILE="/Users/mfethe/.openclaw/logs/gateway.err.log"
FLAG_FILE="/Users/mfethe/openclaw-shared/workspace/agents/macklemore/oauth_alerts.json"
ALERT_FLAG="/Users/mfethe/openclaw-shared/workspace/agents/macklemore/oauth_alert_sent.flag"
TODAY=$(date +%Y-%m-%d)

python3 - "$LOG_FILE" "$FLAG_FILE" "$TODAY" << 'PYEOF'
import json, sys, re, glob, os
from collections import defaultdict
from datetime import datetime, timezone

log_file, flag_file, today = sys.argv[1], sys.argv[2], sys.argv[3]
now_ms = datetime.now(timezone.utc).timestamp() * 1000
warn_window_ms = 7 * 24 * 3600 * 1000  # 7 days ahead

alerts = []

# --- 1. Proactive: scan auth-profiles.json files for expired/expiring tokens ---
profile_dirs = glob.glob(os.path.expanduser("~/.openclaw/agents/*/agent/auth-profiles.json"))
profile_dirs.append(os.path.expanduser("~/.openclaw/agents/feature-dev-setup/agent/auth-profiles.json"))

seen_providers = set()
for pfile in set(profile_dirs):
    try:
        with open(pfile) as f:
            data = json.load(f)
        for name, profile in data.get("profiles", {}).items():
            if profile.get("type") != "oauth":
                continue
            provider = profile.get("provider", name.split(":")[0])
            if provider in seen_providers:
                continue
            expires = profile.get("expires")
            if expires is None:
                continue
            seen_providers.add(provider)
            age_ms = expires - now_ms
            if age_ms < 0:
                alerts.append({
                    "provider": provider,
                    "source": "token_expiry",
                    "action": "re-auth required",
                    "detail": f"EXPIRED {abs(int(age_ms/86400000))}d ago"
                })
            elif age_ms < warn_window_ms:
                alerts.append({
                    "provider": provider,
                    "source": "token_expiry",
                    "action": "refresh soon",
                    "detail": f"expires in {int(age_ms/86400000)}d"
                })
    except Exception:
        pass

# --- 2. Reactive: scan gateway logs for OAuth failures ---
try:
    with open(log_file) as f:
        lines = f.readlines()[-1000:]
    counts = defaultdict(int)
    for line in lines:
        m = re.search(r'OAuth token refresh failed for ([^:]+):', line)
        if m:
            counts[m.group(1).strip()] += 1
    for provider, count in counts.items():
        if count > 5 and not any(a["provider"] == provider for a in alerts):
            alerts.append({
                "provider": provider,
                "source": "gateway_logs",
                "failure_count": count,
                "action": "re-auth required"
            })
except Exception:
    pass

status = "degraded" if alerts else "ok"
result = {
    "status": status,
    "checked_at": datetime.now(timezone.utc).isoformat(),
    "alerts": alerts
}
with open(flag_file, 'w') as f:
    json.dump(result, f, indent=2)
print(json.dumps(result, indent=2))
PYEOF

# --- Send alert if needed (dedup: once per day per provider) ---
LAST_ALERT=$(cat "$ALERT_FLAG" 2>/dev/null || echo "")

ALERTS=$(python3 -c "
import json, sys
data = json.load(open('$FLAG_FILE'))
alerts = data.get('alerts', [])
if alerts:
    lines = ['🔑 *OAuth Alert* — re-auth needed:']
    for a in alerts:
        detail = a.get('detail', a.get('failure_count', ''))
        lines.append(f\"  • {a['provider']}: {a['action']} ({detail})\")
    lines.append('Run: openclaw auth login <provider>')
    print('\n'.join(lines))
" 2>/dev/null)

if [ -n "$ALERTS" ] && [ "$LAST_ALERT" != "$TODAY" ]; then
    echo "$TODAY" > "$ALERT_FLAG"
    # Send via openclaw message CLI (direct, not dead-letter file)
    openclaw message send --channel telegram --target "7991290678" --message "$ALERTS" 2>/dev/null \
        && echo "✅ OAuth alert sent via Telegram" \
        || { echo "⚠️  Telegram send failed — writing fallback file"; echo "$ALERTS" > /Users/mfethe/openclaw-shared/workspace/agents/macklemore/oauth_pending_alert.txt; }
else
    echo "✅ OAuth alert dedup — already sent today or no alerts"
    # Clean up any stale pending alert file
    rm -f /Users/mfethe/openclaw-shared/workspace/agents/macklemore/oauth_pending_alert.txt
fi

cat "$FLAG_FILE"
