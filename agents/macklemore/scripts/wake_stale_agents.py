import json
import datetime
import subprocess
from datetime import timezone

AGENT_CRONS = {
    "winnie": "947b5fa8-7cf3-46bb-8eba-b38b1e619c8d",
    "rosie": "9fea161a-d61d-4a1a-aa64-1ba7edd3f3c7",
    "lenny": "349915c2-9c10-4091-9cb3-cc2d98d3a48a"
}

try:
    with open('/Users/mfethe/.openclaw/workspace/shared_state/shared-state.json', 'r') as f:
        state = json.load(f)
    
    now = datetime.datetime.now(timezone.utc)
    for agent, data in state.get('agents', {}).items():
        if agent == 'macklemore': continue
        last_hb = data.get('last_heartbeat')
        if last_hb:
            hb_time = datetime.datetime.fromisoformat(last_hb.replace('Z', '+00:00'))
            diff = (now - hb_time).total_seconds()
            if diff > 3600: # 1 hour stale
                print(f"Agent {agent} is stale ({diff/60:.1f} mins). Waking up via cron ID...")
                cron_id = AGENT_CRONS.get(agent)
                if cron_id:
                    print(f"Running cron job {cron_id} for {agent}...")
                    subprocess.run(['openclaw', 'cron', 'run', cron_id], capture_output=True)
                else:
                    print(f"No mapped cron job for {agent}.")
except Exception as e:
    print(f"Error: {e}")