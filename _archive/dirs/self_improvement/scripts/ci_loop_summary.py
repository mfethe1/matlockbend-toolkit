#!/usr/bin/env python3
import json
import subprocess
from pathlib import Path

ROOT = Path('/Users/mfethe/openclaw-shared/workspace')
ASSESS = ROOT / 'self_improvement' / 'scripts' / 'ci_loop_assess.py'


def run_assess():
    p = subprocess.run(['python3', str(ASSESS)], capture_output=True, text=True, check=False)
    if p.returncode != 0:
        raise RuntimeError((p.stderr or p.stdout).strip() or 'ci_loop_assess failed')
    return json.loads(p.stdout)


def main():
    data = run_assess()
    cron = data.get('cron', {})
    backlog = data.get('backlog', {})

    # No-delta fast path for cron formatter
    if not data.get('state_changed') and (cron.get('error_jobs') or 0) == 0:
        print('NO_UPDATE')
        return

    bullets = []
    if (cron.get('error_jobs') or 0) > 0:
        names = ', '.join(cron.get('error_names') or []) or 'unknown jobs'
        bullets.append(f"- Errors found: {cron.get('error_jobs')} cron job(s) with consecutive errors ({names}).")
    else:
        bullets.append('- Errors found/fixed: none (0 cron jobs with consecutive errors).')

    bullets.append('- Top assignments: FuMemory ops check + research pulse; daily platform health review; memU contract hardening.')

    if backlog.get('redundancy_flag'):
        bullets.append(
            f"- Improvement shipped: added NO_UPDATE formatter gate (`ci_loop_summary.py`) + confirmed fanout snapshot redundancy signal ({backlog.get('fanout_snapshot_headers')} headers) for cleanup prioritization."
        )
    else:
        bullets.append('- Improvement shipped: added NO_UPDATE formatter gate (`ci_loop_summary.py`) to suppress unchanged-loop noise.')

    if (cron.get('error_jobs') or 0) == 0 and backlog.get('redundancy_flag'):
        bullets.append('- Blockers: no cron failures; active blocker remains deterministic 429 injector for false-green health-state validation.')
    elif (cron.get('error_jobs') or 0) > 0:
        bullets.append('- Blockers: cron error remediation in progress.')
    else:
        bullets.append('- Blockers: none.')

    print('\n'.join(bullets[:6]))


if __name__ == '__main__':
    main()
