#!/usr/bin/env python3
from __future__ import annotations

from pathlib import Path
_HERE = Path(__file__).parent
import json

HIST = _HERE / 'kpi_history.jsonl'
ALERTS = _HERE / 'health_alerts.json'
OUT = _HERE / 'alert_escalation.json'
OUT_MD = _HERE / 'alert_escalation.md'


def main() -> None:
    rows = [json.loads(l) for l in HIST.read_text().splitlines() if l.strip()] if HIST.exists() else []
    alerts = json.loads(ALERTS.read_text()) if ALERTS.exists() else {"alerts": []}

    window = rows[-6:]  # last ~6 hourly runs
    sustained_high = all((r.get('pipeline_risk') == 'HIGH') for r in window) if window else False
    sustained_backlog = all((int(r.get('followups_due') or 0) >= 5) for r in window) if window else False

    escalate = sustained_high and sustained_backlog and len(window) >= 3
    reason = 'Sustained high risk + backlog >=5 for 3+ runs' if escalate else 'No escalation trigger'

    payload = {
        'samples_considered': len(window),
        'sustained_high_risk': sustained_high,
        'sustained_backlog': sustained_backlog,
        'escalate': escalate,
        'reason': reason,
        'active_alert_count': len(alerts.get('alerts', [])),
    }
    OUT.write_text(json.dumps(payload, indent=2))

    lines = [
        '# Alert Escalation Check',
        f"- Samples considered: {payload['samples_considered']}",
        f"- Sustained high risk: {payload['sustained_high_risk']}",
        f"- Sustained backlog: {payload['sustained_backlog']}",
        f"- Escalate: {payload['escalate']}",
        f"- Reason: {payload['reason']}",
        f"- Active alert count: {payload['active_alert_count']}",
    ]
    OUT_MD.write_text('\n'.join(lines) + '\n')
    print(f'wrote={OUT}')
    print(f'wrote={OUT_MD}')
    print(f"escalate={payload['escalate']} reason={payload['reason']}")


if __name__ == '__main__':
    main()
