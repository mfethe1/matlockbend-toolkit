#!/usr/bin/env python3
from __future__ import annotations

from collections import Counter
from pathlib import Path
_HERE = Path(__file__).parent
import re

LOG = _HERE / 'send_log_2026-02-16.txt'


def main() -> None:
    if not LOG.exists():
        print('missing_log')
        return
    status = Counter()
    domains = Counter()
    rows = 0
    for line in LOG.read_text().splitlines():
        if not line.strip():
            continue
        rows += 1
        m_status = re.search(r"status=([^/]+)", line)
        m_rec = re.search(r"recipient=([^/ ]+)", line)
        if m_status:
            status[m_status.group(1).strip()] += 1
        if m_rec:
            dom = m_rec.group(1).strip().split('@')[-1].lower()
            domains[dom] += 1

    sent = status.get('SENT', 0)
    print(f'total={rows}')
    print(f'sent={sent}')
    print(f'sent_rate={sent/rows:.2%}' if rows else 'sent_rate=0.00%')
    top = ', '.join(f'{d}:{c}' for d, c in domains.most_common(5))
    print(f'top_domains={top}')


if __name__ == '__main__':
    main()
