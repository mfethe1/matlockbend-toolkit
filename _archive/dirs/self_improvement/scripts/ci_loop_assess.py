#!/usr/bin/env python3
import json
import re
import subprocess
from pathlib import Path

ROOT = Path('/Users/mfethe/openclaw-shared/workspace')
BACKLOG = ROOT / 'BACKLOG.md'
STATE_PATH = ROOT / 'self_improvement' / 'state' / 'ci_loop_assess_state.json'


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


def _signature(out):
    return {
        'error_jobs': out.get('cron', {}).get('error_jobs'),
        'error_names': out.get('cron', {}).get('error_names', []),
        'redundancy_flag': out.get('backlog', {}).get('redundancy_flag'),
        'fanout_snapshot_headers': out.get('backlog', {}).get('fanout_snapshot_headers'),
    }


def _load_prev_signature():
    if not STATE_PATH.exists():
        return None
    try:
        prev = json.loads(STATE_PATH.read_text(encoding='utf-8'))
        return prev.get('signature')
    except Exception:
        return None


def _persist_signature(sig):
    STATE_PATH.parent.mkdir(parents=True, exist_ok=True)
    STATE_PATH.write_text(json.dumps({'signature': sig}, indent=2) + '\n', encoding='utf-8')


def main():
    out = {
        'cron': cron_stats(),
        'backlog': backlog_redundancy(),
    }
    sig = _signature(out)
    prev_sig = _load_prev_signature()
    state_changed = prev_sig != sig
    out['state_changed'] = state_changed
    out['state_signature'] = sig
    if state_changed:
        _persist_signature(sig)
    print(json.dumps(out, indent=2))


if __name__ == '__main__':
    main()
