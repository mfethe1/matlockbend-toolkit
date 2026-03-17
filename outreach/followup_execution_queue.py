#!/usr/bin/env python3
from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path
_HERE = Path(__file__).parent
import csv
import json

INP = _HERE / 'followup_schedule_snapshot.json'
OUT_CSV = _HERE / 'followup_execution_queue.csv'
OUT_MD = _HERE / 'followup_execution_queue.md'


def main() -> None:
    if not INP.exists():
        print('missing_conversion_metrics')
        return

    data = json.loads(INP.read_text())
    queue = data.get('followup_queue', data.get('priority_queue', []))

    # Rank by priority then age overdue desc
    def key(r: dict):
        p = 0 if r.get('priority') == 'P1' else 1
        return (p, -(r.get('urgency_score', 0)), -(r.get('age_days_overdue', 0)))

    queue = sorted(queue, key=key)

    with OUT_CSV.open('w', newline='') as f:
        w = csv.writer(f)
        w.writerow([
            'rank', 'priority', 'urgency_score', 'overdue_hours', 'age_days_overdue',
            'sla_breach_level', 'due_at', 'company', 'recipient', 'recommended_action'
        ])
        for i, r in enumerate(queue, 1):
            urgency = float(r.get('urgency_score', 0) or 0)
            overdue_hours = float(r.get('overdue_hours', 0) or 0)
            if overdue_hours >= 96:
                breach = 'SEV-1'
            elif overdue_hours >= 48:
                breach = 'SEV-2'
            elif overdue_hours >= 24:
                breach = 'SEV-3'
            else:
                breach = 'ON_TIME_WINDOW'
            action = 'Send follow-up now' if urgency >= 80 or r.get('priority') == 'P1' or breach in {'SEV-1', 'SEV-2'} else 'Send follow-up today'
            w.writerow([
                i, r.get('priority'), urgency, overdue_hours, r.get('age_days_overdue', 0),
                breach, r.get('due_at', ''), r.get('company'), r.get('recipient'), action
            ])

    lines = [
        '# Follow-up Execution Queue',
        f"- Generated: {datetime.now(timezone.utc).isoformat()}",
        f"- Total due: {len(queue)}",
        '',
    ]
    for i, r in enumerate(queue, 1):
        urgency = float(r.get('urgency_score', 0) or 0)
        overdue_hours = float(r.get('overdue_hours', 0) or 0)
        if overdue_hours >= 96:
            breach = 'SEV-1'
        elif overdue_hours >= 48:
            breach = 'SEV-2'
        elif overdue_hours >= 24:
            breach = 'SEV-3'
        else:
            breach = 'ON_TIME_WINDOW'
        lines.append(
            f"- #{i} [{r.get('priority','P2')}] {r.get('recipient')} ({r.get('company')}) "
            f"urgency={urgency:.1f} overdue={overdue_hours:.1f}h {breach} (due {r.get('due_at','n/a')}) -> "
            f"{'Send follow-up now' if urgency >= 80 or r.get('priority')=='P1' or breach in {'SEV-1','SEV-2'} else 'Send today'}"
        )

    OUT_MD.write_text('\n'.join(lines) + '\n')
    print(f'wrote={OUT_CSV}')
    print(f'wrote={OUT_MD}')
    print(f'queue_size={len(queue)} p1={sum(1 for r in queue if r.get("priority")=="P1")}')


if __name__ == '__main__':
    main()
