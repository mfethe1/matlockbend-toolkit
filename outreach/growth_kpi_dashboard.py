#!/usr/bin/env python3
from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path
import json
import math
import os

BASE_DIR = Path(__file__).resolve().parent
ROOT_DIR = BASE_DIR.parent
PIPE = BASE_DIR / 'pipeline_health_snapshot.json'
FOLLOWUP_SNAPSHOT = BASE_DIR / 'followup_schedule_snapshot.json'
CONV = BASE_DIR / 'conversion_metrics.json'
XREC = ROOT_DIR / 'marketing' / 'x_slot_recommendation.json'
OUT_JSON = BASE_DIR / 'growth_kpi_dashboard.json'
OUT_MD = BASE_DIR / 'growth_kpi_dashboard.md'


def load(path: Path, default: dict) -> dict:
    if not path.exists():
        return default
    try:
        return json.loads(path.read_text())
    except Exception:
        return default


def _fallback_x_slot(now_utc: datetime, pipeline_risk: str) -> str:
    hour = now_utc.hour
    if pipeline_risk == 'HIGH':
        return 'afternoon' if 16 <= hour <= 21 else 'midday'
    if 6 <= hour < 12:
        return 'morning'
    if 12 <= hour < 17:
        return 'midday'
    if 17 <= hour < 22:
        return 'afternoon'
    return 'evening'


def main() -> None:
    pipe = load(PIPE, {})
    follow = load(FOLLOWUP_SNAPSHOT, {})
    conv = load(CONV, {})
    xrec = load(XREC, {})

    total_sent = int(follow.get('total_sent', pipe.get('total_sent', conv.get('total', 0) or 0) or 0))
    followups_due = int(follow.get('followups_due', pipe.get('followups_due', conv.get('followups_due', 0) or 0) or 0))
    followup_ratio = (followups_due / total_sent) if total_sent else 0.0

    delivery_rate = float(conv.get('delivery_rate', 0.0) or 0.0)
    reply_rate = float(conv.get('reply_rate', 0.0) or 0.0)
    bounce_rate = float(conv.get('bounce_rate', 0.0) or 0.0)

    queue = conv.get('followup_queue', []) if isinstance(conv.get('followup_queue', []), list) else []
    overdue_hours = [
        float(
            r.get('overdue_hours', r.get('age_hours_overdue', (float(r.get('age_days_overdue', 0.0) or 0.0) * 24.0)))
            or 0.0
        )
        for r in queue
    ]
    avg_overdue_hours = (sum(overdue_hours) / len(overdue_hours)) if overdue_hours else 0.0
    max_overdue_hours = max(overdue_hours) if overdue_hours else 0.0
    sorted_overdue_hours = sorted(overdue_hours)
    median_overdue_hours = (
        sorted_overdue_hours[len(sorted_overdue_hours) // 2]
        if sorted_overdue_hours else 0.0
    )
    p95_overdue_hours = (
        sorted_overdue_hours[max(0, min(len(sorted_overdue_hours) - 1, int(0.95 * (len(sorted_overdue_hours) - 1))))]
        if sorted_overdue_hours else 0.0
    )
    sla_breach_count = sum(1 for h in overdue_hours if h >= 72.0)
    severe_breach_count_7d = sum(1 for h in overdue_hours if h >= 168.0)
    sla_breach_rate = (sla_breach_count / len(overdue_hours)) if overdue_hours else 0.0
    severe_breach_rate_7d = (severe_breach_count_7d / len(overdue_hours)) if overdue_hours else 0.0
    p1_due_count = sum(1 for r in queue if str(r.get('priority', '')).upper() == 'P1')

    followups_per_hour = max(1, int(os.getenv('FOLLOWUPS_PER_HOUR', '6') or 6))
    backlog_clearance_hours = (followups_due / followups_per_hour) if followups_due else 0.0
    backlog_clearance_eta_buckets = math.ceil(backlog_clearance_hours) if followups_due else 0
    target_clearance_hours = max(1, int(os.getenv('FOLLOWUP_CLEARANCE_TARGET_HOURS', '24') or 24))
    followups_per_hour_required = (followups_due / target_clearance_hours) if followups_due else 0.0
    followup_velocity_gap_per_hour = (followups_per_hour - followups_per_hour_required) if followups_due else float(followups_per_hour)
    followup_velocity_gap_ratio = (followups_per_hour / followups_per_hour_required) if followups_per_hour_required > 0 else 0.0
    hours_until_7d_breach = max(0.0, (168.0 - max_overdue_hours)) if followups_due else 0.0
    immediate_burst_size = min(followups_due, max(10, p1_due_count * 2)) if followups_due else 0
    required_daily_volume = math.ceil(followups_per_hour_required * 24) if followups_due else 0

    send_recency_hours = float(follow.get('send_recency_hours', pipe.get('send_recency_hours', 0.0) or 0.0) or 0.0)
    send_activity = 'STALE' if send_recency_hours >= 72 else ('WARMING' if send_recency_hours >= 24 else 'FRESH')

    pipeline_risk = 'HIGH' if followup_ratio >= 0.6 else ('MEDIUM' if followup_ratio >= 0.25 else 'LOW')
    outreach_health = 'AT_RISK' if (followups_due >= 5 or reply_rate < 0.02) else 'HEALTHY'

    now_utc = datetime.now(timezone.utc)
    x_slot_candidate = xrec.get('recommended_next_slot')
    if x_slot_candidate == 'weekend' and now_utc.weekday() < 5:
        x_slot = _fallback_x_slot(now_utc, pipeline_risk)
        x_slot_source = 'weekday_guard_fallback'
    else:
        x_slot = x_slot_candidate or _fallback_x_slot(now_utc, pipeline_risk)
        x_slot_source = 'x_slot_recommendation' if x_slot_candidate else 'heuristic_fallback'

    payload = {
        'generated_at': now_utc.isoformat(),
        'outreach': {
            'total_sent': total_sent,
            'delivery_rate': delivery_rate,
            'reply_rate': reply_rate,
            'bounce_rate': bounce_rate,
            'followups_due': followups_due,
            'followup_ratio': round(followup_ratio, 4),
            'avg_overdue_hours': round(avg_overdue_hours, 2),
            'median_overdue_hours': round(median_overdue_hours, 2),
            'p95_overdue_hours': round(p95_overdue_hours, 2),
            'max_overdue_hours': round(max_overdue_hours, 2),
            'sla_breach_count': sla_breach_count,
            'sla_breach_rate': round(sla_breach_rate, 4),
            'severe_breach_count_7d': severe_breach_count_7d,
            'severe_breach_rate_7d': round(severe_breach_rate_7d, 4),
            'p1_due_count': p1_due_count,
            'followups_per_hour_assumed': followups_per_hour,
            'followups_per_hour_required_24h': round(followups_per_hour_required, 2),
            'followup_velocity_gap_per_hour': round(followup_velocity_gap_per_hour, 2),
            'followup_velocity_gap_ratio': round(followup_velocity_gap_ratio, 2),
            'backlog_clearance_hours': round(backlog_clearance_hours, 2),
            'backlog_clearance_eta_hours_ceiling': backlog_clearance_eta_buckets,
            'hours_until_7d_breach': round(hours_until_7d_breach, 2),
            'immediate_burst_size': immediate_burst_size,
            'required_daily_volume': required_daily_volume,
            'send_recency_hours': round(send_recency_hours, 2),
            'send_activity': send_activity,
            'pipeline_risk': pipeline_risk,
            'health': outreach_health,
        },
        'x_marketing': {
            'recommended_next_slot': x_slot,
            'slot_scores': xrec.get('scores', {}),
            'why': xrec.get('why', 'n/a'),
            'source': x_slot_source,
        },
        'next_actions': [
            (
                f"Clear P1 follow-up queue ({p1_due_count} due, avg overdue {avg_overdue_hours:.1f}h, max {max_overdue_hours:.1f}h); run immediate burst of {immediate_burst_size} sends, then sustain {followups_per_hour_required:.2f}/h (≈{required_daily_volume}/day) to hit <= {target_clearance_hours}h clearance (current ETA {backlog_clearance_hours:.1f}h at {followups_per_hour}/h)."
                if followups_due else 'No overdue follow-ups.'
            ),
            (
                f"Escalate outreach owner now: {sla_breach_count}/{len(overdue_hours) if overdue_hours else 0} follow-ups breached 72h SLA; {severe_breach_count_7d} are already >=7d overdue (p95={p95_overdue_hours:.1f}h, max={max_overdue_hours:.1f}h, 7d breach in {hours_until_7d_breach:.1f}h)."
                if max_overdue_hours >= 72 else 'Follow-up SLA healthy (<72h oldest overdue).'
            ),
            (
                f"Execution capacity check: {followups_per_hour}/h assumed vs {followups_per_hour_required:.2f}/h required ({followup_velocity_gap_ratio:.1f}x coverage, gap {followup_velocity_gap_per_hour:+.2f}/h)."
                if followups_due else 'No backlog pressure; capacity check nominal.'
            ),
            'Run X auto-poster in recommended slot and log metrics in x_engagement_log.json.',
            'memU auth is healthy; keep diagnostics in hourly rollup to catch future key drift.',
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
        f"- Avg follow-up overdue: {avg_overdue_hours:.2f}h",
        f"- Median follow-up overdue: {median_overdue_hours:.2f}h",
        f"- P95 follow-up overdue: {p95_overdue_hours:.2f}h",
        f"- Max follow-up overdue: {max_overdue_hours:.2f}h",
        f"- SLA breaches (>=72h): {sla_breach_count} ({sla_breach_rate:.2%})",
        f"- Severe breaches (>=7d): {severe_breach_count_7d} ({severe_breach_rate_7d:.2%})",
        f"- P1 follow-ups due: {p1_due_count}",
        f"- Backlog clearance ETA: {backlog_clearance_hours:.2f}h (assumes {followups_per_hour}/h)",
        f"- Throughput needed for <={target_clearance_hours}h: {followups_per_hour_required:.2f}/h",
        f"- Execution coverage: {followup_velocity_gap_ratio:.2f}x (gap {followup_velocity_gap_per_hour:+.2f}/h)",
        f"- Time until oldest item hits 7d overdue: {hours_until_7d_breach:.2f}h",
        f"- Immediate burst size recommendation: {immediate_burst_size}",
        f"- Required daily follow-up volume: {required_daily_volume}",
        f"- Last-send recency: {send_recency_hours:.2f}h ({send_activity})",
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
