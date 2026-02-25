#!/usr/bin/env python3
import json
import re
import subprocess
from pathlib import Path

ROOT = Path('/Users/mfethe/openclaw-shared/workspace')
BACKLOG = ROOT / 'BACKLOG.md'


def run(cmd):
    return subprocess.run(cmd, capture_output=True, text=True, check=False)


def cron_stats():
    p = run(['openclaw', 'cron', 'list', '--json'])
    if p.returncode != 0:
        return {'error': p.stderr.strip() or p.stdout.strip()}
    data = json.loads(p.stdout)
    jobs = data.get('jobs', [])
    errs = [j for j in jobs if (j.get('state', {}).get('consecutiveErrors') or 0) > 0]
    running = [j for j in jobs if j.get('state', {}).get('runningAtMs')]
    return {
        'total_jobs': len(jobs),
        'error_jobs': len(errs),
        'running_jobs': len(running),
        'error_names': [j.get('name') or j.get('id') for j in errs],
    }


def backlog_redundancy():
    text = BACKLOG.read_text(encoding='utf-8') if BACKLOG.exists() else ''
    fanout_blocks = re.findall(r'^## BuildBid 2h Backlog Pull \+ Fanout.*$', text, flags=re.M)
    # consider >3 snapshots as triage noise
    return {
        'fanout_snapshot_headers': len(fanout_blocks),
        'redundancy_flag': len(fanout_blocks) > 3,
    }


def main():
    out = {
        'cron': cron_stats(),
        'backlog': backlog_redundancy(),
    }
    print(json.dumps(out, indent=2))


if __name__ == '__main__':
    main()
