#!/usr/bin/env python3
from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path
import json

SRC = Path('outreach/ops_scorecard.json')
OUT = Path('outreach/ops_score_history.jsonl')


def main() -> None:
    if not SRC.exists():
        print('missing_ops_scorecard')
        return
    s = json.loads(SRC.read_text())
    row = {
        'ts': datetime.now(timezone.utc).isoformat(),
        'score': s.get('score'),
        'band': s.get('band'),
        'inputs': s.get('inputs', {}),
    }
    with OUT.open('a') as f:
        f.write(json.dumps(row) + '\n')
    print(f'wrote={OUT}')
    print(f"score={row['score']} band={row['band']}")


if __name__ == '__main__':
    main()
