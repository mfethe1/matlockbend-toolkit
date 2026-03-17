#!/usr/bin/env python3
from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path
_HERE = Path(__file__).parent
import json

SRC = _HERE / 'ops_scorecard.json'
OUT = _HERE / 'ops_score_history.jsonl'


def _hour_bucket(ts: str) -> str:
    return ts[:13]  # YYYY-MM-DDTHH


def _last_row(path: Path) -> dict | None:
    if not path.exists():
        return None
    lines = [l for l in path.read_text().splitlines() if l.strip()]
    if not lines:
        return None
    return json.loads(lines[-1])


def main() -> None:
    if not SRC.exists():
        print('missing_ops_scorecard')
        return
    s = json.loads(SRC.read_text())
    now = datetime.now(timezone.utc).isoformat()
    row = {
        'ts': now,
        'score': s.get('score'),
        'band': s.get('band'),
        'inputs': s.get('inputs', {}),
    }

    last = _last_row(OUT)
    if last and _hour_bucket(str(last.get('ts', ''))) == _hour_bucket(now):
        print(f'skipped={OUT} reason=already_logged_this_hour')
        return

    with OUT.open('a') as f:
        f.write(json.dumps(row) + '\n')
    print(f'wrote={OUT}')
    print(f"score={row['score']} band={row['band']}")


if __name__ == '__main__':
    main()
