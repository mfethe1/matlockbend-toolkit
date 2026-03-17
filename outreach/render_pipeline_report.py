#!/usr/bin/env python3
from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path
_HERE = Path(__file__).parent
import json

IN = _HERE / 'pipeline_health_snapshot.json'
OUT = _HERE / 'pipeline_health_snapshot.md'


def main() -> None:
    if not IN.exists():
        print('missing_snapshot_json')
        return
    data = json.loads(IN.read_text())
    now = datetime.now(timezone.utc)
    generated_at = datetime.fromisoformat(data['generated_at'])
    age_hours = (now - generated_at).total_seconds() / 3600
    followups_due = int(data.get('followups_due', 0))
    sent_rate = float(data.get('sent_rate', 0.0))
    risk = 'HIGH' if followups_due >= 5 else ('MEDIUM' if followups_due >= 2 else 'LOW')

    lines = [
        '# Outreach Pipeline Health Snapshot',
        f"- Generated: {data['generated_at']}",
        f"- Snapshot age (hours): {age_hours:.2f}",
        f"- Total sent: {data.get('total_sent', 0)}",
        f"- Sent rate: {sent_rate:.2%}",
        f"- Follow-ups due: {followups_due}",
        f"- Risk level: {risk}",
        '- Top domains: ' + ', '.join(f"{d}({c})" for d, c in data.get('top_domains', [])),
        '',
        '## Due Recipients',
    ]
    for r in data.get('due_recipients', []):
        lines.append(f"- {r['recipient']} | {r['company']} | due_at={r['due_at']}")

    OUT.write_text('\n'.join(lines) + '\n')
    print(f'wrote={OUT}')
    print(f'risk={risk} followups_due={followups_due} sent_rate={sent_rate:.2%}')


if __name__ == '__main__':
    main()
