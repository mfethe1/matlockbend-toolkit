#!/usr/bin/env python3
from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path
import json

_HERE = Path(__file__).parent
ROLLUP = _HERE / 'hourly_health_rollup.json'
TREND = _HERE / 'kpi_trend_report.json'
OUT = _HERE / 'health_alerts.json'
OUT_MD = _HERE / 'health_alerts.md'


def main() -> None:
    roll = json.loads(ROLLUP.read_text()) if ROLLUP.exists() else {}
    trend = json.loads(TREND.read_text()) if TREND.exists() else {}

    s = roll.get('summary', {})
    followups_due = int(s.get('followups_due') or 0)
    reply_rate = float(s.get('reply_rate') or 0.0)
    high_risk_ratio = float(s.get('high_risk_ratio') or 0.0)

    alerts = []
    if followups_due >= 5:
        alerts.append({'severity': 'high', 'code': 'FOLLOWUP_BACKLOG', 'msg': f'{followups_due} follow-ups overdue'})
    if reply_rate < 0.02:
        alerts.append({'severity': 'medium', 'code': 'LOW_REPLY_RATE', 'msg': f'reply_rate={reply_rate:.2%}'})
    if high_risk_ratio >= 0.8:
        alerts.append({'severity': 'high', 'code': 'SUSTAINED_HIGH_RISK', 'msg': f'high_risk_ratio={high_risk_ratio:.2%}'})
    if trend.get('trend') == 'worsening':
        alerts.append({'severity': 'high', 'code': 'TREND_WORSENING', 'msg': 'followups trend worsening'})

    sev_rank = {'low': 1, 'medium': 2, 'high': 3}
    alerts.sort(key=lambda a: sev_rank[a['severity']], reverse=True)

    payload = {
        'generated_at': datetime.now(timezone.utc).isoformat(),
        'count': len(alerts),
        'top_severity': alerts[0]['severity'] if alerts else 'none',
        'alerts': alerts,
    }
    OUT.write_text(json.dumps(payload, indent=2))

    lines = ['# Outreach Health Alerts', f"- Generated: {payload['generated_at']}", f"- Alert count: {payload['count']}", f"- Top severity: {payload['top_severity']}", '']
    for a in alerts:
        lines.append(f"- [{a['severity'].upper()}] {a['code']}: {a['msg']}")
    if not alerts:
        lines.append('- No active alerts.')
    OUT_MD.write_text('\n'.join(lines) + '\n')

    print(f'wrote={OUT}')
    print(f'wrote={OUT_MD}')
    print(f"alerts={payload['count']} top_severity={payload['top_severity']}")


if __name__ == '__main__':
    main()
