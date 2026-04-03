import json
import sys
import datetime
import subprocess
from datetime import timezone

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
                print(f"Agent {agent} is stale ({diff/60:.1f} mins). Waking up via cron...")
                # Try to wake via openclaw CLI
                subprocess.run(['openclaw', 'cron', 'run', f'session:{agent}'], capture_output=True)
except Exception as e:
    print(f"Error: {e}")
