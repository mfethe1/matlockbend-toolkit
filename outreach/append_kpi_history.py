#!/usr/bin/env python3
from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path
import json

DASH = Path('outreach/growth_kpi_dashboard.json')
OUT = Path('outreach/kpi_history.jsonl')


def main() -> None:
    if not DASH.exists():
        print('missing_dashboard')
        return
    d = json.loads(DASH.read_text())
    o = d.get('outreach', {})
    x = d.get('x_marketing', {})
    row = {
        'ts': datetime.now(timezone.utc).isoformat(),
        'health': o.get('health'),
        'pipeline_risk': o.get('pipeline_risk'),
        'total_sent': o.get('total_sent'),
        'followups_due': o.get('followups_due'),
        'reply_rate': o.get('reply_rate'),
        'bounce_rate': o.get('bounce_rate'),
        'x_slot': x.get('recommended_next_slot'),
    }
    OUT.parent.mkdir(parents=True, exist_ok=True)
    with OUT.open('a') as f:
        f.write(json.dumps(row) + '\n')
    print(f'wrote={OUT}')
    print(f"health={row['health']} followups_due={row['followups_due']} x_slot={row['x_slot']}")


if __name__ == '__main__':
    main()
