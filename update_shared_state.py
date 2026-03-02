import json
import datetime

path = "/Volumes/Edrive/Projects/agent-coordination/shared-state.json"
try:
    with open(path, "r") as f:
        data = json.load(f)
except Exception:
    pass

data["last_updated"] = datetime.datetime.now().isoformat()
data["updated_by"] = "Macklemore"

if "macklemore" in data.get("agent_status", {}):
    data["agent_status"]["macklemore"]["last_checkpoint"] = datetime.datetime.now().isoformat()
    data["agent_status"]["macklemore"]["doing"] = "Updating backlog, recovered from timeout, closed bb-3d-002, bb-ai-001, bb-core-006."
    data["agent_status"]["macklemore"]["blocked_on"] = None

with open(path, "w") as f:
    json.dump(data, f, indent=2)
