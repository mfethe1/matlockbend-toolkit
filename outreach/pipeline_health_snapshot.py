#!/usr/bin/env python3
from __future__ import annotations

from collections import Counter
from datetime import datetime, timedelta, timezone
from pathlib import Path
import json
import re

LOG_GLOB = 'send_log_*.txt'
ROOT = Path(__file__).resolve().parents[1]
LOG_DIR = ROOT / 'outreach'
OUT_JSON = ROOT / 'outreach' / 'pipeline_health_snapshot.json'
OUT_MD = ROOT / 'outreach' / 'pipeline_health_snapshot.md'
FOLLOWUP_DAYS = 3


def iter_log_files() -> list[Path]:
    return sorted(LOG_DIR.glob(LOG_GLOB))


def parse_rows() -> tuple[list[dict], list[Path]]:
    log_files = iter_log_files()
    rows = []
    for log_file in log_files:
        for line in log_file.read_text().splitlines():
            if not line.strip():
                continue
            ts = re.match(r'^(\d{4}-\d{2}-\d{2}T[^ ]+)', line)
            status = re.search(r'status=([^/]+)', line)
            recipient = re.search(r'recipient=([^/ ]+)', line)
            company = re.search(r'company=([^/]+)', line)
            msg_type = re.search(r'type=([^/ ]+)', line)
            if not ts or not recipient:
                continue
            rows.append(
                {
                    'sent_at': datetime.fromisoformat(ts.group(1).replace('Z', '+00:00')),
                    'status': (status.group(1).strip() if status else 'UNKNOWN'),
                    'recipient': recipient.group(1).strip(),
                    'company': (company.group(1).strip() if company else 'unknown'),
                    'type': (msg_type.group(1).strip() if msg_type else 'initial'),
                }
            )
    return rows, log_files


def risk_level(total: int, due_count: int, max_overdue_days: int) -> str:
    if total == 0:
        return 'LOW'
    due_ratio = due_count / total
    if due_ratio >= 0.40 or max_overdue_days >= 7:
        return 'HIGH'
    if due_ratio >= 0.15 or max_overdue_days >= 3:
        return 'MEDIUM'
    return 'LOW'


def render_markdown(payload: dict) -> str:
    top_domains = payload.get('top_domains', [])
    due_recipients = payload.get('due_recipients', [])
    lines = [
        '# Outreach Pipeline Health Snapshot',
        f"- Generated: {payload['generated_at']}",
        f"- Total sent: {payload.get('total_sent', 0)}",
        f"- Last sent at: {payload.get('last_sent_at', 'none')}",
        f"- Hours since last send: {payload.get('hours_since_last_send', 'n/a')}",
        f"- Activity status: {payload.get('activity_status', 'UNKNOWN')}",
        f"- Sent rate: {float(payload.get('sent_rate', 0.0)):.2%}",
        f"- Sent rate 7d: {float(payload.get('sent_rate_7d', 0.0)):.2%} ({payload.get('recent_messages_7d', 0)} msgs)",
        f"- Status counts: {', '.join(f'{k}={v}' for k, v in payload.get('status_counts', {}).items())}",
        f"- Follow-ups due: {payload.get('followups_due', 0)}",
        f"- Max overdue days: {payload.get('max_overdue_days', 0)}",
        f"- Risk level: {payload.get('risk_level', 'LOW')}",
        '- Top domains: ' + (', '.join(f"{d}({c})" for d, c in top_domains) if top_domains else 'none'),
        '',
        '## Due Recipients',
    ]
    if not due_recipients:
        lines.append('- none')
    else:
        for r in due_recipients:
            lines.append(
                f"- {r['recipient']} | {r['company']} | due_at={r['due_at']} | overdue_days={r['overdue_days']}"
            )
    return '\n'.join(lines) + '\n'


def main() -> None:
    now = datetime.now(timezone.utc)
    rows, log_files = parse_rows()
    status_counts = Counter(r['status'] for r in rows)
    domains = Counter(r['recipient'].split('@')[-1].lower() for r in rows)

    # Track recipients who already received a follow-up
    followed_up: set[str] = {r['recipient'] for r in rows if r.get('type') == 'followup'}

    due = []
    for r in rows:
        if r.get('type') != 'initial':
            continue
        if r['recipient'] in followed_up:
            continue
        due_at = r['sent_at'] + timedelta(days=FOLLOWUP_DAYS)
        if now >= due_at:
            overdue_days = int((now - due_at).total_seconds() // 86400)
            due.append({**r, 'due_at': due_at, 'overdue_days': overdue_days})

    due_sorted = sorted(due, key=lambda r: r['overdue_days'], reverse=True)
    max_overdue_days = max((r['overdue_days'] for r in due_sorted), default=0)
    risk = risk_level(len(rows), len(due_sorted), max_overdue_days)

    last_sent_at = max((r['sent_at'] for r in rows), default=None)
    if last_sent_at is None:
        hours_since_last_send = None
        activity_status = 'NO_ACTIVITY'
    else:
        hours_since_last_send = round((now - last_sent_at).total_seconds() / 3600, 2)
        if hours_since_last_send <= 24:
            activity_status = 'ACTIVE'
        elif hours_since_last_send <= 72:
            activity_status = 'IDLE_1_TO_3_DAYS'
        else:
            activity_status = 'STALE_OVER_3_DAYS'

    recent_cutoff = now - timedelta(days=7)
    recent_rows = [r for r in rows if r['sent_at'] >= recent_cutoff]
    sent_rate_7d = (sum(1 for r in recent_rows if r['status'] == 'SENT') / len(recent_rows)) if recent_rows else 0.0

    payload = {
        'generated_at': now.isoformat(),
        'log_files_used': [str(p) for p in log_files],
        'total_sent': len(rows),
        'last_sent_at': (last_sent_at.isoformat() if last_sent_at else None),
        'hours_since_last_send': hours_since_last_send,
        'activity_status': activity_status,
        'status_counts': dict(status_counts),
        'sent_rate': (status_counts.get('SENT', 0) / len(rows)) if rows else 0.0,
        'sent_rate_7d': sent_rate_7d,
        'recent_messages_7d': len(recent_rows),
        'followups_due': len(due_sorted),
        'max_overdue_days': max_overdue_days,
        'risk_level': risk,
        'top_domains': domains.most_common(5),
        'due_recipients': [
            {
                'recipient': r['recipient'],
                'company': r['company'],
                'due_at': r['due_at'].isoformat(),
                'overdue_days': r['overdue_days'],
            }
            for r in due_sorted[:20]
        ],
    }

    OUT_JSON.write_text(json.dumps(payload, indent=2))
    OUT_MD.write_text(render_markdown(payload))

    print(f'wrote_json={OUT_JSON}')
    print(f'wrote_md={OUT_MD}')
    print(f'log_files={len(log_files)}')
    print(f"window=7d messages={payload['recent_messages_7d']}")
    print(
        f"total_sent={payload["total_sent"]} followups_due={payload["followups_due"]} "
        f"max_overdue_days={payload["max_overdue_days"]} risk={payload["risk_level"]} "
        f"sent_rate={payload["sent_rate"]:.2%} sent_rate_7d={payload["sent_rate_7d"]:.2%} "
        f"activity={payload["activity_status"]} hours_since_last_send={payload["hours_since_last_send"]}"
    )


if __name__ == '__main__':
    main()
