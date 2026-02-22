#!/usr/bin/env python3
from __future__ import annotations

from datetime import datetime, timedelta, timezone
from pathlib import Path
import re

LOG = Path('outreach/send_log_2026-02-16.txt')
FOLLOWUP_DAYS = 3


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


def main() -> None:
    if not LOG.exists():
        print('missing_log')
        return
    now = datetime.now(timezone.utc)
    rows = [parse_line(l) for l in LOG.read_text().splitlines() if l.strip()]
    rows = [r for r in rows if r]
    overdue = []
    for r in rows:
        due = r['sent_at'] + timedelta(days=FOLLOWUP_DAYS)
        if now >= due:
            overdue.append((r, due))
    print(f'total_sent={len(rows)}')
    print(f'followups_due={len(overdue)}')
    for r, due in overdue[:10]:
        print(f"DUE {r['recipient']} | {r['company']} | due_at={due.isoformat()}")


if __name__ == '__main__':
    main()
