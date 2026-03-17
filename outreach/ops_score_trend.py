#!/usr/bin/env python3
from __future__ import annotations

from pathlib import Path
_HERE = Path(__file__).parent
import json

HIST = _HERE / 'ops_score_history.jsonl'
OUT = _HERE / 'ops_score_trend.json'
OUT_MD = _HERE / 'ops_score_trend.md'


def main() -> None:
    rows = [json.loads(l) for l in HIST.read_text().splitlines() if l.strip()] if HIST.exists() else []
    if not rows:
        print('missing_history')
        return
    w = rows[-24:]
    scores = [float(r.get('score') or 0.0) for r in w]
    avg = sum(scores) / len(scores)
    delta = scores[-1] - scores[0]
    trend = 'improving' if delta > 2 else ('worsening' if delta < -2 else 'flat')
    payload = {
        'samples': len(w),
        'latest_score': scores[-1],
        'average_score': round(avg, 2),
        'delta': round(delta, 2),
        'trend': trend,
    }
    OUT.write_text(json.dumps(payload, indent=2))
    OUT_MD.write_text(
        '\n'.join([
            '# Ops Score Trend',
            f"- Samples: {payload['samples']}",
            f"- Latest score: {payload['latest_score']}",
            f"- Average score: {payload['average_score']}",
            f"- Delta: {payload['delta']} ({payload['trend']})",
        ]) + '\n'
    )
    print(f'wrote={OUT}')
    print(f'wrote={OUT_MD}')
    print(f"trend={trend} latest={scores[-1]} avg={avg:.2f}")


if __name__ == '__main__':
    main()
