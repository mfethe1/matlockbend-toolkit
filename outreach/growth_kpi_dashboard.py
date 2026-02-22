#!/usr/bin/env python3
from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path
import json

PIPE = Path('outreach/pipeline_health_snapshot.json')
CONV = Path('outreach/conversion_metrics.json')
XREC = Path('marketing/x_slot_recommendation.json')
OUT_JSON = Path('outreach/growth_kpi_dashboard.json')
OUT_MD = Path('outreach/growth_kpi_dashboard.md')


def load(path: Path, default: dict) -> dict:
    if not path.exists():
        return default
    try:
        return json.loads(path.read_text())
    except Exception:
        return default


def main() -> None:
    pipe = load(PIPE, {})
    conv = load(CONV, {})
    xrec = load(XREC, {})

    total_sent = int(pipe.get('total_sent', conv.get('total', 0) or 0))
    followups_due = int(pipe.get('followups_due', conv.get('followups_due', 0) or 0))
    followup_ratio = (followups_due / total_sent) if total_sent else 0.0

    delivery_rate = float(conv.get('delivery_rate', 0.0) or 0.0)
    reply_rate = float(conv.get('reply_rate', 0.0) or 0.0)
    bounce_rate = float(conv.get('bounce_rate', 0.0) or 0.0)

    pipeline_risk = 'HIGH' if followup_ratio >= 0.6 else ('MEDIUM' if followup_ratio >= 0.25 else 'LOW')
    outreach_health = 'AT_RISK' if (followups_due >= 5 or reply_rate < 0.02) else 'HEALTHY'

    payload = {
        'generated_at': datetime.now(timezone.utc).isoformat(),
        'outreach': {
            'total_sent': total_sent,
            'delivery_rate': delivery_rate,
            'reply_rate': reply_rate,
            'bounce_rate': bounce_rate,
            'followups_due': followups_due,
            'followup_ratio': round(followup_ratio, 4),
            'pipeline_risk': pipeline_risk,
            'health': outreach_health,
        },
        'x_marketing': {
            'recommended_next_slot': xrec.get('recommended_next_slot', 'midday'),
            'slot_scores': xrec.get('scores', {}),
            'why': xrec.get('why', 'n/a'),
        },
        'next_actions': [
            'Clear P1 follow-up queue before sending new cold emails.' if followups_due else 'No overdue follow-ups.',
            'Run X auto-poster in recommended slot and log metrics in x_engagement_log.json.',
            'Rotate/fix memU API key so shared memory writes can resume.',
        ],
    }

    OUT_JSON.write_text(json.dumps(payload, indent=2))

    lines = [
        '# Growth KPI Dashboard',
        f"- Generated: {payload['generated_at']}",
        f"- Outreach health: {outreach_health}",
        f"- Pipeline risk: {pipeline_risk}",
        f"- Total sent: {total_sent}",
        f"- Delivery rate: {delivery_rate:.2%}",
        f"- Reply rate: {reply_rate:.2%}",
        f"- Bounce rate: {bounce_rate:.2%}",
        f"- Follow-ups due: {followups_due} ({followup_ratio:.2%} of sent)",
        f"- X recommended slot: {payload['x_marketing']['recommended_next_slot']}",
        '',
        '## Next Actions',
    ]
    lines.extend([f"- {a}" for a in payload['next_actions']])
    OUT_MD.write_text('\n'.join(lines) + '\n')

    print(f'wrote={OUT_JSON}')
    print(f'wrote={OUT_MD}')
    print(f"outreach_health={outreach_health} pipeline_risk={pipeline_risk} x_slot={payload['x_marketing']['recommended_next_slot']}")


if __name__ == '__main__':
    main()
