#!/usr/bin/env python3
from __future__ import annotations

from collections import Counter
from datetime import datetime, timedelta, timezone
from pathlib import Path
_HERE = Path(__file__).parent
import json
import math
import re

LOG_GLOB = 'send_log_*.txt'
LOG_DIR = Path('outreach')
SNAPSHOT = _HERE / 'followup_schedule_snapshot.json'
SUPPRESSION_FILE = _HERE / 'suppression_list.json'
FOLLOWUP_DAYS = 3
UPCOMING_WINDOW_HOURS = 24
MAX_TOUCHES = 5  # suppress after this many total contacts


def iter_log_files() -> list[Path]:
    return sorted(LOG_DIR.glob(LOG_GLOB))


def parse_line(line: str):
    ts = re.match(r'^(\d{4}-\d{2}-\d{2}T[^ ]+)', line)
    rec = re.search(r'recipient=([^/ ]+)', line)
    company = re.search(r'company=([^/]+)', line)
    if not ts or not rec:
        return None
    sent_at = datetime.fromisoformat(ts.group(1).replace('Z', '+00:00'))
    return {
        'sent_at': sent_at,
        'recipient': rec.group(1).strip(),
        'company': (company.group(1).strip() if company else 'unknown'),
    }


def overdue_bucket(days_overdue: float) -> str:
    if days_overdue < 1:
        return '<1d'
    if days_overdue < 3:
        return '1-3d'
    if days_overdue < 7:
        return '3-7d'
    return '7d+'


def latest_touch_by_recipient(rows: list[dict]) -> list[dict]:
    latest: dict[str, dict] = {}
    for row in rows:
        recipient = row['recipient']
        prev = latest.get(recipient)
        if prev is None or row['sent_at'] > prev['sent_at']:
            latest[recipient] = row
    return list(latest.values())


def main() -> None:
    log_files = iter_log_files()
    if not log_files:
        print('missing_log')
        return

    now = datetime.now(timezone.utc)
    rows = []
    for log_file in log_files:
        rows.extend(parse_line(l) for l in log_file.read_text().splitlines() if l.strip())
    rows = [r for r in rows if r]

    # Load suppression list
    suppressed_emails: set[str] = set()
    if SUPPRESSION_FILE.exists():
        try:
            supp = json.loads(SUPPRESSION_FILE.read_text())
            suppressed_emails = {e['email'] for e in supp.get('suppressed', [])}
        except Exception:
            pass

    # Count touches per recipient; suppress those exceeding MAX_TOUCHES
    touch_counts: dict[str, int] = {}
    for r in rows:
        touch_counts[r['recipient']] = touch_counts.get(r['recipient'], 0) + 1
    max_touch_suppressed = {e for e, c in touch_counts.items() if c >= MAX_TOUCHES}
    suppressed_emails |= max_touch_suppressed

    rows_latest = [r for r in latest_touch_by_recipient(rows) if r['recipient'] not in suppressed_emails]

    overdue = []
    upcoming = []
    for r in rows_latest:
        due = r['sent_at'] + timedelta(days=FOLLOWUP_DAYS)
        if now >= due:
            overdue_days = (now - due).total_seconds() / 86400
            overdue.append((r, due, overdue_days))
        elif due <= now + timedelta(hours=UPCOMING_WINDOW_HOURS):
            upcoming.append((r, due))

    newest_sent_at = max((r['sent_at'] for r in rows), default=None)
    send_recency_hours = ((now - newest_sent_at).total_seconds() / 3600) if newest_sent_at else None
    email_send_health = 'ok'
    if send_recency_hours is None:
        email_send_health = 'no_data'
    elif send_recency_hours > 72:
        email_send_health = 'stale'

    sends_last_24h = sum(1 for r in rows if (now - r['sent_at']) <= timedelta(hours=24))
    sends_prev_24h = sum(1 for r in rows if timedelta(hours=24) < (now - r['sent_at']) <= timedelta(hours=48))
    sends_last_7d = sum(1 for r in rows if (now - r['sent_at']) <= timedelta(days=7))
    avg_sends_per_day_7d = sends_last_7d / 7
    sent_times_7d = sorted(r['sent_at'] for r in rows if (now - r['sent_at']) <= timedelta(days=7))
    send_cadence_gap_max_hours_7d = 0.0
    if sent_times_7d:
        gaps_hours = []
        prev_ts = now
        for ts in reversed(sent_times_7d):
            gaps_hours.append((prev_ts - ts).total_seconds() / 3600)
            prev_ts = ts
        # Include the oldest-in-window trailing span to the 7d window floor so large intra-week freezes are visible.
        window_floor = now - timedelta(days=7)
        gaps_hours.append((prev_ts - window_floor).total_seconds() / 3600)
        send_cadence_gap_max_hours_7d = max(gaps_hours) if gaps_hours else 0.0
    elif rows and send_recency_hours is not None:
        # No sends inside the 7d window => treat as full-window freeze (capped at 168h).
        send_cadence_gap_max_hours_7d = min(send_recency_hours, 7 * 24)

    send_stall_risk_tier = 'low'
    if send_recency_hours is None:
        send_stall_risk_tier = 'unknown'
    elif send_recency_hours >= 168:
        send_stall_risk_tier = 'critical'
    elif send_recency_hours >= 72:
        send_stall_risk_tier = 'high'
    elif send_recency_hours >= 36:
        send_stall_risk_tier = 'elevated'
    send_drought_days = (send_recency_hours / 24.0) if send_recency_hours is not None else None

    buckets = Counter(overdue_bucket(days) for _, _, days in overdue)
    severe_overdue = sum(1 for _, _, days in overdue if days >= 3)
    seven_day_breached = sum(1 for _, _, days in overdue if days >= 4)
    seven_day_breach_within_24h = sum(1 for _, _, days in overdue if 3 <= days < 4)
    hours_until_next_7d_breach = min((max((4 - days) * 24, 0.0) for _, _, days in overdue), default=None)
    median_overdue_days = 0.0
    if overdue:
        sorted_days = sorted(days for _, _, days in overdue)
        n_days = len(sorted_days)
        mid = n_days // 2
        if n_days % 2 == 1:
            median_overdue_days = sorted_days[mid]
        else:
            median_overdue_days = (sorted_days[mid - 1] + sorted_days[mid]) / 2

    health = 'on_track'
    if severe_overdue > 0:
        health = 'at_risk'
    if buckets.get('7d+', 0) > 0:
        health = 'critical'
    if email_send_health == 'stale' and len(overdue) > 0:
        health = 'critical'

    oldest_due_at = min((due for _, due, _ in overdue), default=None)
    oldest_overdue_days = max((days for _, _, days in overdue), default=0.0)
    overdue_load_days = sum(days for _, _, days in overdue)
    followup_sla_breach_rate = (len(overdue) / len(rows_latest)) if rows_latest else 0.0
    hours_to_clear_24h_sla = 24.0
    required_followups_per_hour = (len(overdue) / hours_to_clear_24h_sla) if overdue else 0.0
    required_followups_per_hour_weighted = ((len(overdue) + overdue_load_days) / hours_to_clear_24h_sla) if overdue else 0.0
    required_followups_per_hour_weighted_48h_clear = ((len(overdue) + overdue_load_days) / 48.0) if overdue else 0.0
    projected_days_to_clear_at_current_rate = None
    if avg_sends_per_day_7d > 0 and overdue:
        projected_days_to_clear_at_current_rate = len(overdue) / avg_sends_per_day_7d

    target_clear_days = 7
    required_sends_per_day_7d_clear = (len(overdue) / target_clear_days) if overdue else 0.0
    required_sends_per_day_48h_clear = (len(overdue) / 2.0) if overdue else 0.0
    required_sends_next_24h_48h_clear = math.ceil(required_sends_per_day_48h_clear) if overdue else 0
    required_sends_next_12h_48h_clear = math.ceil(len(overdue) / 4.0) if overdue else 0
    required_sends_next_6h_48h_clear = math.ceil(len(overdue) / 8.0) if overdue else 0
    sends_last_12h = sum(1 for r in rows if (now - r['sent_at']) <= timedelta(hours=12))
    sends_last_6h = sum(1 for r in rows if (now - r['sent_at']) <= timedelta(hours=6))
    send_velocity_delta_24h = sends_last_24h - sends_prev_24h
    send_velocity_ratio_24h = (sends_last_24h / sends_prev_24h) if sends_prev_24h > 0 else (1.0 if sends_last_24h > 0 else 0.0)
    capacity_gap_sends_next_24h = max(required_sends_next_24h_48h_clear - sends_last_24h, 0)
    capacity_gap_sends_next_12h = max(required_sends_next_12h_48h_clear - sends_last_12h, 0)
    capacity_gap_sends_next_6h = max(required_sends_next_6h_48h_clear - sends_last_6h, 0)
    capacity_gap_sends_per_day = max(required_sends_per_day_7d_clear - avg_sends_per_day_7d, 0.0)
    capacity_gap_sends_per_day_48h = max(required_sends_per_day_48h_clear - avg_sends_per_day_7d, 0.0)
    clearance_feasibility_48h = 1.0 if required_sends_per_day_48h_clear <= 0 else (avg_sends_per_day_7d / required_sends_per_day_48h_clear)
    recovery_pace_ratio_24h = 1.0 if required_sends_next_24h_48h_clear <= 0 else (sends_last_24h / required_sends_next_24h_48h_clear)
    if recovery_pace_ratio_24h >= 1.0:
        recovery_mode = 'on_pace'
    elif recovery_pace_ratio_24h >= 0.5:
        recovery_mode = 'lagging'
    else:
        recovery_mode = 'stalled'
    # Composite urgency index (0-100): combines age, load, throughput gaps, and stale cadence.
    urgency_index = min(
        100.0,
        (min(oldest_overdue_days, 14.0) / 14.0) * 30.0
        + (min(overdue_load_days, 42.0) / 42.0) * 25.0
        + min(capacity_gap_sends_per_day_48h * 8.0, 25.0)
        + min(max(send_recency_hours or 0.0, 0.0) / 24.0 * 5.0, 20.0),
    )

    clearance_scenarios = {}
    if overdue:
        for sends_per_day in (2, 5, 10):
            clearance_scenarios[f'{sends_per_day}_per_day'] = round(len(overdue) / sends_per_day, 2)

    prioritized_overdue = sorted(overdue, key=lambda item: item[2], reverse=True)
    recommended_batch_size_now = min(25, len(prioritized_overdue))
    priority_queue = [
        {
            'recipient': r['recipient'],
            'company': r['company'],
            'due_at': due.isoformat(),
            'overdue_days': round(days, 2),
            'priority': 'P0' if days >= 7 else ('P1' if days >= 3 else 'P2'),
        }
        for r, due, days in prioritized_overdue[:recommended_batch_size_now]
    ]

    next_action = 'monitor'
    if len(overdue) > 0 and email_send_health == 'stale':
        next_action = 'resume_sending_now'
    elif len(overdue) > 0:
        next_action = 'process_followup_queue'
    if urgency_index >= 85:
        next_action = 'launch_recovery_sprint'

    snapshot = {
        'generated_at': now.isoformat(),
        'log_files_used': [str(p) for p in log_files],
        'total_sent': len(rows),
        'unique_recipients': len(rows_latest),
        'followups_due': len(overdue),
        'followups_due_next_24h': len(upcoming),
        'overdue_buckets': dict(buckets),
        'severe_overdue': severe_overdue,
        'seven_day_breached': seven_day_breached,
        'seven_day_breach_within_24h': seven_day_breach_within_24h,
        'hours_until_next_7d_breach': round(hours_until_next_7d_breach, 2) if hours_until_next_7d_breach is not None else None,
        'median_overdue_days': round(median_overdue_days, 2),
        'oldest_due_at': oldest_due_at.isoformat() if oldest_due_at else None,
        'oldest_overdue_days': round(oldest_overdue_days, 2),
        'overdue_load_days': round(overdue_load_days, 2),
        'last_sent_at': newest_sent_at.isoformat() if newest_sent_at else None,
        'send_recency_hours': round(send_recency_hours, 2) if send_recency_hours is not None else None,
        'send_drought_days': round(send_drought_days, 2) if send_drought_days is not None else None,
        'send_stall_risk_tier': send_stall_risk_tier,
        'email_send_health': email_send_health,
        'health': health,
        'followup_sla_breach_rate': round(followup_sla_breach_rate, 4),
        'required_followups_per_hour_24h_clear': round(required_followups_per_hour, 2),
        'required_followups_per_hour_weighted_24h_clear': round(required_followups_per_hour_weighted, 2),
        'required_followups_per_hour_weighted_48h_clear': round(required_followups_per_hour_weighted_48h_clear, 2),
        'sends_last_6h': sends_last_6h,
        'sends_last_12h': sends_last_12h,
        'sends_last_24h': sends_last_24h,
        'sends_prev_24h': sends_prev_24h,
        'send_velocity_delta_24h': send_velocity_delta_24h,
        'send_velocity_ratio_24h': round(send_velocity_ratio_24h, 3),
        'send_cadence_gap_max_hours_7d': round(send_cadence_gap_max_hours_7d, 2),
        'sends_last_7d': sends_last_7d,
        'avg_sends_per_day_7d': round(avg_sends_per_day_7d, 2),
        'required_sends_per_day_7d_clear': round(required_sends_per_day_7d_clear, 2),
        'required_sends_per_day_48h_clear': round(required_sends_per_day_48h_clear, 2),
        'required_sends_next_24h_48h_clear': required_sends_next_24h_48h_clear,
        'required_sends_next_12h_48h_clear': required_sends_next_12h_48h_clear,
        'required_sends_next_6h_48h_clear': required_sends_next_6h_48h_clear,
        'capacity_gap_sends_next_24h': capacity_gap_sends_next_24h,
        'capacity_gap_sends_next_12h': capacity_gap_sends_next_12h,
        'capacity_gap_sends_next_6h': capacity_gap_sends_next_6h,
        'capacity_gap_sends_per_day': round(capacity_gap_sends_per_day, 2),
        'capacity_gap_sends_per_day_48h': round(capacity_gap_sends_per_day_48h, 2),
        'clearance_feasibility_48h': round(clearance_feasibility_48h, 3),
        'recovery_pace_ratio_24h': round(recovery_pace_ratio_24h, 3),
        'recovery_mode': recovery_mode,
        'urgency_index': round(urgency_index, 1),
        'projected_days_to_clear_at_current_rate': round(projected_days_to_clear_at_current_rate, 2) if projected_days_to_clear_at_current_rate is not None else None,
        'clearance_scenarios_days': clearance_scenarios,
        'next_action': next_action,
        'recommended_batch_size_now': recommended_batch_size_now,
        'priority_queue': priority_queue,
    }
    SNAPSHOT.write_text(json.dumps(snapshot, indent=2) + '\n')

    print(f'log_files={len(log_files)}')
    print(f'total_sent={len(rows)}')
    print(f'unique_recipients={len(rows_latest)}')
    print(f'followups_due={len(overdue)}')
    print(f'followups_due_next_24h={len(upcoming)}')
    print(f'severe_overdue={severe_overdue}')
    print(f'seven_day_breached={seven_day_breached}')
    print(f'seven_day_breach_within_24h={seven_day_breach_within_24h}')
    print('hours_until_next_7d_breach=' + (f"{hours_until_next_7d_breach:.2f}" if hours_until_next_7d_breach is not None else 'none'))
    print(f'last_sent_at={newest_sent_at.isoformat() if newest_sent_at else "none"}')
    print(f'send_recency_hours={round(send_recency_hours, 2) if send_recency_hours is not None else "none"}')
    print('send_drought_days=' + (f"{send_drought_days:.2f}" if send_drought_days is not None else 'none'))
    print(f'send_stall_risk_tier={send_stall_risk_tier}')
    print(f'email_send_health={email_send_health}')
    print(f'health={health}')
    print(f'followup_sla_breach_rate={followup_sla_breach_rate:.2%}')
    print(f'overdue_load_days={overdue_load_days:.2f}')
    print(f'required_followups_per_hour_24h_clear={required_followups_per_hour:.2f}')
    print(f'required_followups_per_hour_weighted_24h_clear={required_followups_per_hour_weighted:.2f}')
    print(f'required_followups_per_hour_weighted_48h_clear={required_followups_per_hour_weighted_48h_clear:.2f}')
    print(f'sends_last_6h={sends_last_6h}')
    print(f'sends_last_12h={sends_last_12h}')
    print(f'sends_last_24h={sends_last_24h}')
    print(f'sends_prev_24h={sends_prev_24h}')
    print(f'send_velocity_delta_24h={send_velocity_delta_24h}')
    print(f'send_velocity_ratio_24h={send_velocity_ratio_24h:.3f}')
    print(f'send_cadence_gap_max_hours_7d={send_cadence_gap_max_hours_7d:.2f}')
    print(f'sends_last_7d={sends_last_7d}')
    print(f'avg_sends_per_day_7d={avg_sends_per_day_7d:.2f}')
    print(f'required_sends_per_day_7d_clear={required_sends_per_day_7d_clear:.2f}')
    print(f'required_sends_per_day_48h_clear={required_sends_per_day_48h_clear:.2f}')
    print(f'required_sends_next_24h_48h_clear={required_sends_next_24h_48h_clear}')
    print(f'required_sends_next_12h_48h_clear={required_sends_next_12h_48h_clear}')
    print(f'required_sends_next_6h_48h_clear={required_sends_next_6h_48h_clear}')
    print(f'capacity_gap_sends_next_24h={capacity_gap_sends_next_24h}')
    print(f'capacity_gap_sends_next_12h={capacity_gap_sends_next_12h}')
    print(f'capacity_gap_sends_next_6h={capacity_gap_sends_next_6h}')
    print(f'capacity_gap_sends_per_day={capacity_gap_sends_per_day:.2f}')
    print(f'capacity_gap_sends_per_day_48h={capacity_gap_sends_per_day_48h:.2f}')
    print(f'clearance_feasibility_48h={clearance_feasibility_48h:.3f}')
    print(f'recovery_pace_ratio_24h={recovery_pace_ratio_24h:.3f}')
    print(f'recovery_mode={recovery_mode}')
    print(f'urgency_index={urgency_index:.1f}')
    print('projected_days_to_clear_at_current_rate=' + (f"{projected_days_to_clear_at_current_rate:.2f}" if projected_days_to_clear_at_current_rate is not None else 'none'))
    if clearance_scenarios:
        print('clearance_scenarios_days=' + ','.join(f'{k}:{v}' for k, v in clearance_scenarios.items()))
    print(f'next_action={next_action}')
    if overdue:
        print('overdue_buckets=' + ','.join(f'{k}:{buckets[k]}' for k in ['<1d', '1-3d', '3-7d', '7d+'] if buckets.get(k, 0)))
        print(f'recommended_batch_size_now={recommended_batch_size_now}')

    for r, due, _days in prioritized_overdue[:10]:
        print(f"DUE {r['recipient']} | {r['company']} | due_at={due.isoformat()}")


if __name__ == '__main__':
    main()
