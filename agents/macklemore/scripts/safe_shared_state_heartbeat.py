#!/usr/bin/env python3
import argparse, datetime as dt, json, sys
from pathlib import Path

def utc_now_iso():
    return dt.datetime.now(dt.timezone.utc).replace(microsecond=0).isoformat().replace('+00:00','Z')

def load_json(path: Path):
    raw = path.read_text(encoding='utf-8')
    if not raw.strip():
        raise ValueError(f'{path} is empty')
    return json.loads(raw)

def update_payload(data, agent: str, status: str, task: str):
    payload = {
        'last_heartbeat': utc_now_iso(),
        'status': status,
        'current_task': task,
    }
    if not isinstance(data, dict):
        raise ValueError('shared-state root must be an object')
    agents = data.get('agents')
    if isinstance(agents, dict):
        entry = agents.get(agent)
        if entry is None:
            entry = {'name': agent}
        elif not isinstance(entry, dict):
            raise ValueError(f'agents.{agent} is not an object')
        entry.update(payload)
        agents[agent] = entry
        return data
    if isinstance(agents, list):
        for item in agents:
            if isinstance(item, dict) and str(item.get('name','')).lower() == agent.lower():
                item.update(payload)
                return data
        agents.append({'name': agent, **payload})
        return data
    raise ValueError("shared-state.json missing supported 'agents' structure")

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('path')
    ap.add_argument('--agent', default='macklemore')
    ap.add_argument('--status', default='active')
    ap.add_argument('--task', default='Hourly self-improvement')
    args = ap.parse_args()

    path = Path(args.path)
    if not path.exists():
        print(f'ERROR: {path} missing', file=sys.stderr)
        return 2
    try:
        data = load_json(path)
        updated = update_payload(data, args.agent, args.status, args.task)
    except Exception as exc:
        print(f'ERROR: refusing to write invalid shared state: {exc}', file=sys.stderr)
        return 3

    rendered = json.dumps(updated, indent=2) + '\n'
    path.write_text(rendered, encoding='utf-8')
    print(f'updated:{path}')
    return 0

if __name__ == '__main__':
    raise SystemExit(main())
