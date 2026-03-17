#!/usr/bin/env python3
from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path
_HERE = Path(__file__).parent
import json

DASH = _HERE / 'growth_kpi_dashboard.json'
OUT = _HERE / 'kpi_history.jsonl'


def _hour_bucket(ts: str) -> str:
    return ts[:13]  # YYYY-MM-DDTHH


def _last_row(path: Path) -> dict | None:
    if not path.exists():
        return None
    lines = [l for l in path.read_text().splitlines() if l.strip()]
    if not lines:
        return None
    return json.loads(lines[-1])


def main() -> None:
    if not DASH.exists():
        print('missing_dashboard')
        return
    d = json.loads(DASH.read_text())
    o = d.get('outreach', {})
    x = d.get('x_marketing', {})
    now = datetime.now(timezone.utc).isoformat()
    row = {
        'ts': now,
        'health': o.get('health'),
        'pipeline_risk': o.get('pipeline_risk'),
        'total_sent': o.get('total_sent'),
        'followups_due': o.get('followups_due'),
        'reply_rate': o.get('reply_rate'),
        'bounce_rate': o.get('bounce_rate'),
        'x_slot': x.get('recommended_next_slot'),
    }

    last = _last_row(OUT)
    if last and _hour_bucket(str(last.get('ts', ''))) == _hour_bucket(now):
        print(f'skipped={OUT} reason=already_logged_this_hour')
        return

    OUT.parent.mkdir(parents=True, exist_ok=True)
    with OUT.open('a') as f:
        f.write(json.dumps(row) + '\n')
    print(f'wrote={OUT}')
    print(f"health={row['health']} followups_due={row['followups_due']} x_slot={row['x_slot']}")


if __name__ == '__main__':
    main()
