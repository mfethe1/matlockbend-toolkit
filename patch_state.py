import json
import datetime

try:
    with open('/Users/mfethe/.openclaw/workspace/shared_state/shared-state.json', 'r') as f:
        data = json.load(f)
except Exception:
    data = {"agents": {}}

now_utc = datetime.datetime.utcnow().replace(microsecond=0).isoformat() + "Z"

if "winnie" not in data.get("agents", {}):
    if "agents" not in data:
        data["agents"] = {}
    data["agents"]["winnie"] = {}

data["agents"]["winnie"]["last_heartbeat"] = now_utc
data["agents"]["winnie"]["status"] = "active"
data["agents"]["winnie"]["current_task"] = "Checking JiraFlow frontend and memU health, seeking UX improvement"
data["last_updated"] = now_utc

with open('/Users/mfethe/.openclaw/workspace/shared_state/shared-state.json', 'w') as f:
    json.dump(data, f, indent=2)
