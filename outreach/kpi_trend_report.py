#!/usr/bin/env python3
from __future__ import annotations

from pathlib import Path
_HERE = Path(__file__).parent
import json

HIST = _HERE / 'kpi_history.jsonl'
OUT_JSON = _HERE / 'kpi_trend_report.json'
OUT_MD = _HERE / 'kpi_trend_report.md'


def main() -> None:
    if not HIST.exists():
        print('missing_history')
        return

    rows = [json.loads(l) for l in HIST.read_text().splitlines() if l.strip()]
    if not rows:
        print('empty_history')
        return

    last = rows[-1]
    window = rows[-24:]  # last 24 hourly samples max

    avg_reply = sum(float(r.get('reply_rate') or 0.0) for r in window) / len(window)
    avg_followups = sum(int(r.get('followups_due') or 0) for r in window) / len(window)
    high_risk_count = sum(1 for r in window if r.get('pipeline_risk') == 'HIGH')

    first_f = int(window[0].get('followups_due') or 0)
    last_f = int(window[-1].get('followups_due') or 0)
    delta_followups = last_f - first_f

    trend = 'improving' if delta_followups < 0 else ('worsening' if delta_followups > 0 else 'flat')

    payload = {
        'samples': len(window),
        'latest': last,
        'avg_reply_rate': round(avg_reply, 4),
        'avg_followups_due': round(avg_followups, 2),
        'high_risk_ratio': round(high_risk_count / len(window), 4),
        'followups_delta': delta_followups,
        'trend': trend,
    }
    OUT_JSON.write_text(json.dumps(payload, indent=2))

    lines = [
        '# KPI Trend Report',
        f"- Samples: {payload['samples']}",
        f"- Latest health: {last.get('health')}",
        f"- Latest followups_due: {last.get('followups_due')}",
        f"- Avg reply rate: {payload['avg_reply_rate']:.2%}",
        f"- Avg followups_due: {payload['avg_followups_due']}",
        f"- High-risk ratio: {payload['high_risk_ratio']:.2%}",
        f"- Followups delta: {payload['followups_delta']} ({payload['trend']})",
    ]
    OUT_MD.write_text('\n'.join(lines) + '\n')

    print(f'wrote={OUT_JSON}')
    print(f'wrote={OUT_MD}')
    print(f"trend={trend} avg_reply={payload['avg_reply_rate']:.2%} high_risk_ratio={payload['high_risk_ratio']:.2%}")


if __name__ == '__main__':
    main()
