import json
import os

filepath = '/Users/mfethe/.openclaw/workspace/shared_state/shared-state.json'
with open(filepath, 'r') as f:
    data = json.load(f)

# Ensure 'agents' object exists
if 'agents' not in data:
    data['agents'] = {}

# Move root level capitalized or lowercase agent keys into 'agents' and delete from root
agents_to_normalize = ['macklemore', 'winnie', 'rosie', 'lenny', 'mack']
for key in list(data.keys()):
    if key.lower() in agents_to_normalize:
        agent_name = key.lower()
        if agent_name == 'mack':
            agent_name = 'macklemore'
        
        # Merge into agents object
        if agent_name not in data['agents']:
            data['agents'][agent_name] = {}
        
        # Prefer latest heartbeat if multiple exist
        if 'last_heartbeat' in data[key]:
            data['agents'][agent_name]['last_heartbeat'] = data[key]['last_heartbeat']
        if 'current_task' in data[key]:
            data['agents'][agent_name]['current_task'] = data[key]['current_task']
        if 'status' in data[key]:
            data['agents'][agent_name]['status'] = data[key]['status']
        
        # Delete root key
        del data[key]

# Also clean up agent_states if present
if 'agent_states' in data:
    for key, val in data['agent_states'].items():
        agent_name = key.lower()
        if agent_name == 'mack':
            agent_name = 'macklemore'
        if agent_name not in data['agents']:
            data['agents'][agent_name] = {}
        if 'last_heartbeat' in val:
            data['agents'][agent_name]['last_heartbeat'] = val['last_heartbeat']
        if 'current_task' in val:
            data['agents'][agent_name]['current_task'] = val['current_task']
        if 'status' in val:
            data['agents'][agent_name]['status'] = val['status']
    del data['agent_states']

with open(filepath, 'w') as f:
    json.dump(data, f, indent=2)

print("Normalized shared-state.json.")
