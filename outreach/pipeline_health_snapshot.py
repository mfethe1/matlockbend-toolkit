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
OUT = ROOT / 'outreach' / 'pipeline_health_snapshot.json'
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
            if not ts or not recipient:
                continue
            rows.append(
                {
                    'sent_at': datetime.fromisoformat(ts.group(1).replace('Z', '+00:00')),
                    'status': (status.group(1).strip() if status else 'UNKNOWN'),
                    'recipient': recipient.group(1).strip(),
                    'company': (company.group(1).strip() if company else 'unknown'),
                }
            )
    return rows, log_files


def main() -> None:
    now = datetime.now(timezone.utc)
    rows, log_files = parse_rows()
    status_counts = Counter(r['status'] for r in rows)
    domains = Counter(r['recipient'].split('@')[-1].lower() for r in rows)
    due = [
        r for r in rows if now >= (r['sent_at'] + timedelta(days=FOLLOWUP_DAYS))
    ]

    payload = {
        'generated_at': now.isoformat(),
        'log_files_used': [str(p) for p in log_files],
        'total_sent': len(rows),
        'status_counts': dict(status_counts),
        'sent_rate': (status_counts.get('SENT', 0) / len(rows)) if rows else 0.0,
        'followups_due': len(due),
        'top_domains': domains.most_common(5),
        'due_recipients': [
            {
                'recipient': r['recipient'],
                'company': r['company'],
                'due_at': (r['sent_at'] + timedelta(days=FOLLOWUP_DAYS)).isoformat(),
            }
            for r in due[:20]
        ],
    }
    OUT.write_text(json.dumps(payload, indent=2))
    print(f'wrote={OUT}')
    print(f'log_files={len(log_files)}')
    print(f"total_sent={payload['total_sent']} followups_due={payload['followups_due']} sent_rate={payload['sent_rate']:.2%}")


if __name__ == '__main__':
    main()
