#!/usr/bin/env python3
from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path
import json

ENG = Path('marketing/x_engagement_log.json')
STATE = Path('marketing/x_post_state.json')
OUT = Path('marketing/x_slot_recommendation.json')

SLOT_HOURS = {
    'morning': (8, 11),
    'midday': (11, 14),
    'evening': (17, 20),
    'weekend': (10, 14),
}


def slot_for_dt(dt: datetime) -> str:
    h = dt.hour
    wd = dt.weekday()
    if wd >= 5 and SLOT_HOURS['weekend'][0] <= h < SLOT_HOURS['weekend'][1]:
        return 'weekend'
    if SLOT_HOURS['morning'][0] <= h < SLOT_HOURS['morning'][1]:
        return 'morning'
    if SLOT_HOURS['midday'][0] <= h < SLOT_HOURS['midday'][1]:
        return 'midday'
    if SLOT_HOURS['evening'][0] <= h < SLOT_HOURS['evening'][1]:
        return 'evening'
    return 'midday'


def load_json(path: Path, default):
    if not path.exists():
        return default
    return json.loads(path.read_text())


def main() -> None:
    eng = load_json(ENG, {})
    state = load_json(STATE, {})

    # Beta priors for Thompson-like score: score=(success+1)/(trials+2)
    trials = {k: 0 for k in SLOT_HOURS}
    success = {k: 0.0 for k in SLOT_HOURS}

    for row in state.get('log', []):
        try:
            dt = datetime.fromisoformat(row['date'])
        except Exception:
            continue
        slot = row.get('slot') or slot_for_dt(dt)
        trials[slot] = trials.get(slot, 0) + 1

    for m in eng.get('mentions', []):
        ts = m.get('created_at')
        metrics = m.get('metrics', {})
        if not ts:
            continue
        dt = datetime.fromisoformat(ts.replace('Z', '+00:00'))
        slot = slot_for_dt(dt)
        trials[slot] = trials.get(slot, 0) + 1
        # weighted engagement proxy
        engagement = (
            metrics.get('like_count', 0)
            + 1.5 * metrics.get('reply_count', 0)
            + 2.0 * metrics.get('retweet_count', 0)
            + 0.1 * metrics.get('impression_count', 0)
        )
        success[slot] = success.get(slot, 0.0) + float(engagement)

    scores = {k: (success[k] + 1.0) / (trials[k] + 2.0) for k in SLOT_HOURS}
    best = max(scores, key=scores.get)

    payload = {
        'generated_at': datetime.now(timezone.utc).isoformat(),
        'scores': scores,
        'trials': trials,
        'engagement_proxy': success,
        'recommended_next_slot': best,
        'why': f"Highest smoothed engagement score ({scores[best]:.3f}) with current sparse data",
    }
    OUT.write_text(json.dumps(payload, indent=2))
    print(f'wrote={OUT}')
    print(f"recommended_next_slot={best} score={scores[best]:.3f}")


if __name__ == '__main__':
    main()
