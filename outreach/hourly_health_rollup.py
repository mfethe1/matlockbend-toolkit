#!/usr/bin/env python3
from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path
import json
import subprocess

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'outreach' / 'hourly_health_rollup.json'
OUT_MD = ROOT / 'outreach' / 'hourly_health_rollup.md'

STEPS = [
    ['python3', 'outreach/pipeline_health_snapshot.py'],
    ['python3', 'outreach/conversion_metrics.py'],
    ['python3', 'outreach/growth_kpi_dashboard.py'],
    ['python3', 'outreach/followup_execution_queue.py'],
    ['python3', 'outreach/followup_schedule_check.py'],
    ['python3', 'outreach/append_kpi_history.py'],
    ['python3', 'outreach/kpi_trend_report.py'],
    ['python3', 'outreach/health_alerts.py'],
    ['python3', 'outreach/alert_escalation_check.py'],
    ['python3', 'tools/memu_auth_diagnostics.py'],
    ['python3', 'outreach/ops_scorecard.py'],
    ['python3', 'outreach/append_ops_score_history.py'],
    ['python3', 'outreach/ops_score_trend.py'],
]


def run_step(cmd: list[str]) -> dict:
    p = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True)
    return {
        'cmd': ' '.join(cmd),
        'code': p.returncode,
        'stdout': p.stdout.strip(),
        'stderr': p.stderr.strip(),
        'ok': p.returncode == 0,
    }


def main() -> None:
    results = [run_step(s) for s in STEPS]
    ok = all(r['ok'] for r in results)
    core_ok = all(r['ok'] for r in results if 'memu_auth_diagnostics.py' not in r['cmd'])

    dash_path = ROOT / 'outreach' / 'growth_kpi_dashboard.json'
    dash = json.loads(dash_path.read_text()) if dash_path.exists() else {}
    outreach = dash.get('outreach', {})

    trend_path = ROOT / 'outreach' / 'kpi_trend_report.json'
    trend = json.loads(trend_path.read_text()) if trend_path.exists() else {}

    alerts_path = ROOT / 'outreach' / 'health_alerts.json'
    alerts = json.loads(alerts_path.read_text()) if alerts_path.exists() else {}

    esc_path = ROOT / 'outreach' / 'alert_escalation.json'
    esc = json.loads(esc_path.read_text()) if esc_path.exists() else {}
    memu_diag_path = ROOT / 'tools' / 'memu_auth_diagnostics_latest.json'
    memu_diag = json.loads(memu_diag_path.read_text()) if memu_diag_path.exists() else {}
    ops_path = ROOT / 'outreach' / 'ops_scorecard.json'
    ops = json.loads(ops_path.read_text()) if ops_path.exists() else {}
    ops_trend_path = ROOT / 'outreach' / 'ops_score_trend.json'
    ops_trend = json.loads(ops_trend_path.read_text()) if ops_trend_path.exists() else {}
    followup_path = ROOT / 'outreach' / 'followup_schedule_snapshot.json'
    followup = json.loads(followup_path.read_text()) if followup_path.exists() else {}

    followups_due = followup.get('followups_due', outreach.get('followups_due', None))

    payload = {
        'generated_at': datetime.now(timezone.utc).isoformat(),
        'ok': ok,
        'core_ok': core_ok,
        'steps': results,
        'summary': {
            'health': outreach.get('health', 'unknown'),
            'pipeline_risk': outreach.get('pipeline_risk', 'unknown'),
            'followups_due': followups_due,
            'severe_overdue': followup.get('severe_overdue', None),
            'send_recency_hours': followup.get('send_recency_hours', None),
            'email_send_health': followup.get('email_send_health', 'unknown'),
            'reply_rate': outreach.get('reply_rate', None),
            'trend': trend.get('trend', 'unknown'),
            'high_risk_ratio': trend.get('high_risk_ratio', None),
            'alert_count': alerts.get('count', 0),
            'top_alert_severity': alerts.get('top_severity', 'none'),
            'escalate': esc.get('escalate', False),
            'escalation_reason': esc.get('reason', 'n/a'),
            'memu_auth_ok': memu_diag.get('ok', False),
            'ops_score': ops.get('score', None),
            'ops_band': ops.get('band', 'unknown'),
            'ops_score_trend': ops_trend.get('trend', 'unknown'),
            'ops_score_delta': ops_trend.get('delta', None),
        },
    }
    OUT.write_text(json.dumps(payload, indent=2))

    status_label = 'OK' if ok else ('DEGRADED' if core_ok else 'FAIL')
    lines = [
        '# Hourly Outreach Health Rollup',
        f"- Generated: {payload['generated_at']}",
        f"- Status: {status_label}",
        f"- Core pipeline ok: {payload['core_ok']}",
        f"- Outreach health: {payload['summary']['health']}",
        f"- Pipeline risk: {payload['summary']['pipeline_risk']}",
        f"- Follow-ups due: {payload['summary']['followups_due']}",
        f"- Severe overdue follow-ups: {payload['summary']['severe_overdue']}",
        f"- Send recency hours: {payload['summary']['send_recency_hours']}",
        f"- Email send health: {payload['summary']['email_send_health']}",
        f"- Reply rate: {payload['summary']['reply_rate']}",
        f"- Trend: {payload['summary']['trend']}",
        f"- High-risk ratio: {payload['summary']['high_risk_ratio']}",
        f"- Alert count: {payload['summary']['alert_count']}",
        f"- Top alert severity: {payload['summary']['top_alert_severity']}",
        f"- Escalate: {payload['summary']['escalate']}",
        f"- Escalation reason: {payload['summary']['escalation_reason']}",
        f"- memU auth ok: {payload['summary']['memu_auth_ok']}",
        f"- Ops score: {payload['summary']['ops_score']} ({payload['summary']['ops_band']})",
        f"- Ops score trend: {payload['summary']['ops_score_trend']} (delta={payload['summary']['ops_score_delta']})",
        '',
        '## Step Results',
    ]
    for r in results:
        lines.append(f"- {'✅' if r['ok'] else '❌'} `{r['cmd']}`")
    OUT_MD.write_text('\n'.join(lines) + '\n')

    print(f'wrote={OUT}')
    print(f'wrote={OUT_MD}')
    print(f"status={status_label} core_ok={core_ok} health={payload['summary']['health']} followups_due={payload['summary']['followups_due']}")


if __name__ == '__main__':
    main()
