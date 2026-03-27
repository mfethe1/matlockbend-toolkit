import json
import datetime

try:
    with open('/Users/mfethe/.openclaw/workspace/shared_state/shared-state.json', 'r') as f:
        data = json.load(f)
except Exception:
    data = {"agents": {}}

now_utc = datetime.datetime.utcnow().replace(microsecond=0).isoformat() + "Z"

data["agents"]["winnie"]["last_heartbeat"] = now_utc
data["agents"]["winnie"]["status"] = "idle"
data["agents"]["winnie"]["current_task"] = "NO_UPDATE"
data["last_updated"] = now_utc

with open('/Users/mfethe/.openclaw/workspace/shared_state/shared-state.json', 'w') as f:
    json.dump(data, f, indent=2)
