import json
from datetime import datetime

with open('/Users/mfethe/.openclaw/workspace/shared_state/shared-state.json', 'r') as f:
    data = json.load(f)

now = datetime.utcnow().strftime('%Y-%m-%dT%H:%M:%SZ')
task = "Winnie Hourly Self-Improvement: Checking JiraFlow / memU"

if 'agents' not in data: data['agents'] = {}
data['agents']['Winnie'] = {"last_heartbeat": now, "status": "active", "current_task": task}
if 'winnie' in data: data['winnie'] = {"last_heartbeat": now, "status": "active", "current_task": task}
if 'agent_states' in data and 'winnie' in data['agent_states']:
    data['agent_states']['winnie'] = {"last_heartbeat": now, "status": "active", "current_task": task}
data['last_updated'] = now

with open('/Users/mfethe/.openclaw/workspace/shared_state/shared-state.json', 'w') as f:
    json.dump(data, f, indent=2)
