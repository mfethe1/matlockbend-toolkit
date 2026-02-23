#!/usr/bin/env python3
from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path
import csv
import json

INP = Path('outreach/conversion_metrics.json')
OUT_CSV = Path('outreach/followup_execution_queue.csv')
OUT_MD = Path('outreach/followup_execution_queue.md')


def main() -> None:
    if not INP.exists():
        print('missing_conversion_metrics')
        return

    data = json.loads(INP.read_text())
    queue = data.get('followup_queue', [])

    # Rank by priority then age overdue desc
    def key(r: dict):
        p = 0 if r.get('priority') == 'P1' else 1
        return (p, -(r.get('urgency_score', 0)), -(r.get('age_days_overdue', 0)))

    queue = sorted(queue, key=key)

    with OUT_CSV.open('w', newline='') as f:
        w = csv.writer(f)
        w.writerow(['rank', 'priority', 'urgency_score', 'overdue_hours', 'age_days_overdue', 'due_at', 'company', 'recipient', 'recommended_action'])
        for i, r in enumerate(queue, 1):
            urgency = float(r.get('urgency_score', 0) or 0)
            action = 'Send follow-up now' if urgency >= 80 or r.get('priority') == 'P1' else 'Send follow-up today'
            w.writerow([i, r.get('priority'), urgency, r.get('overdue_hours', 0), r.get('age_days_overdue', 0), r.get('due_at', ''), r.get('company'), r.get('recipient'), action])

    lines = [
        '# Follow-up Execution Queue',
        f"- Generated: {datetime.now(timezone.utc).isoformat()}",
        f"- Total due: {len(queue)}",
        '',
    ]
    for i, r in enumerate(queue, 1):
        urgency = float(r.get('urgency_score', 0) or 0)
        lines.append(
            f"- #{i} [{r.get('priority','P2')}] {r.get('recipient')} ({r.get('company')}) "
            f"urgency={urgency:.1f} overdue={r.get('overdue_hours',0)}h (due {r.get('due_at','n/a')}) -> "
            f"{'Send follow-up now' if urgency >= 80 or r.get('priority')=='P1' else 'Send today'}"
        )

    OUT_MD.write_text('\n'.join(lines) + '\n')
    print(f'wrote={OUT_CSV}')
    print(f'wrote={OUT_MD}')
    print(f'queue_size={len(queue)} p1={sum(1 for r in queue if r.get("priority")=="P1")}')


if __name__ == '__main__':
    main()
