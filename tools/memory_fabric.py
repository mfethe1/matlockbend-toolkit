#!/usr/bin/env python3
from __future__ import annotations

import argparse
import datetime as dt
import json
import re
from pathlib import Path
from typing import Any

ROOT = Path('/Users/mfethe/openclaw-shared/workspace')
MEM_DIR = ROOT / 'memory'
MEMORY_MD = ROOT / 'MEMORY.md'
HB_STATE = MEM_DIR / 'heartbeat-state.json'
MEMU_QUEUE = ROOT / 'artifacts' / 'memory_fabric' / 'memu_sync_queue.jsonl'

SECTION_HEADERS = [
    '## Personal Preferences',
    '## Project History',
    '## Strategic Notes',
    '## Operational Lessons',
    '## Communication Patterns',
]


def today_path() -> Path:
    return MEM_DIR / f"{dt.date.today().isoformat()}.md"


def _ensure() -> None:
    MEM_DIR.mkdir(parents=True, exist_ok=True)
    MEMU_QUEUE.parent.mkdir(parents=True, exist_ok=True)
    if not HB_STATE.exists():
        _reset_hb_state()
    if not MEMORY_MD.exists():
        MEMORY_MD.write_text('# MEMORY.md\n\n' + '\n'.join(SECTION_HEADERS) + '\n', encoding='utf-8')


def _reset_hb_state() -> dict[str, Any]:
    state = {
        'lastChecks': {
            'errorLog': None,
            'securityAudit': None,
            'lastDailyChecks': None,
        }
    }
    HB_STATE.write_text(json.dumps(state, indent=2), encoding='utf-8')
    return state


def ensure_hb_state() -> dict[str, Any]:
    _ensure()
    try:
        state = json.loads(HB_STATE.read_text(encoding='utf-8'))
        if not isinstance(state, dict) or 'lastChecks' not in state:
            return _reset_hb_state()
        for k in ['errorLog', 'securityAudit', 'lastDailyChecks']:
            state['lastChecks'].setdefault(k, None)
        HB_STATE.write_text(json.dumps(state, indent=2), encoding='utf-8')
        return state
    except Exception:
        return _reset_hb_state()


def append_daily(text: str, source: str = 'chat', tags: str = '') -> dict[str, Any]:
    _ensure()
    p = today_path()
    ts = dt.datetime.now(dt.timezone.utc).isoformat()
    line = f"- [{ts}] ({source}) {text.strip()}"
    if tags.strip():
        line += f" [tags: {tags.strip()}]"
    with p.open('a', encoding='utf-8') as f:
        f.write(line + '\n')

    # Queue to memU sync bridge (shared-state replication path)
    with MEMU_QUEUE.open('a', encoding='utf-8') as q:
        q.write(json.dumps({
            'ts': ts,
            'kind': 'daily_note',
            'path': str(p),
            'text': text.strip(),
            'source': source,
            'tags': tags,
        }) + '\n')
    return {'ok': True, 'path': str(p), 'line': line}


def _read_daily_range(days: int = 7) -> list[tuple[Path, str]]:
    out: list[tuple[Path, str]] = []
    cutoff = dt.date.today() - dt.timedelta(days=days)
    for p in sorted(MEM_DIR.glob('20*.md')):
        try:
            d = dt.date.fromisoformat(p.stem)
        except Exception:
            continue
        if d >= cutoff:
            out.append((p, p.read_text(encoding='utf-8', errors='ignore')))
    return out


def _extract_bullets(text: str) -> list[str]:
    bullets = []
    for ln in text.splitlines():
        if ln.strip().startswith('- '):
            bullets.append(ln.strip()[2:])
    return bullets


def _classify(line: str) -> str:
    low = line.lower()
    if any(x in low for x in ['prefer', 'likes', 'tone', 'style']):
        return '## Communication Patterns'
    if any(x in low for x in ['strategy', 'priority', 'roadmap', 'goal']):
        return '## Strategic Notes'
    if any(x in low for x in ['bug', 'fix', 'failed', 'lesson', 'incident']):
        return '## Operational Lessons'
    if any(x in low for x in ['project', 'launched', 'shipped', 'milestone']):
        return '## Project History'
    return '## Personal Preferences'


def synthesize_week(days: int = 7, max_items: int = 30) -> dict[str, Any]:
    _ensure()
    ranges = _read_daily_range(days)
    candidates = []
    for p, txt in ranges:
        for b in _extract_bullets(txt):
            # durable-ish heuristic: skip obvious ephemeral checklist noise
            if re.search(r'\b(today|tomorrow|in \d+ min|quick check)\b', b.lower()):
                continue
            candidates.append((p, b))

    # dedupe by normalized content
    seen = set()
    selected = []
    for p, b in candidates:
        k = re.sub(r'\W+', '', b.lower())[:180]
        if k in seen:
            continue
        seen.add(k)
        selected.append((p, b))
        if len(selected) >= max_items:
            break

    mem = MEMORY_MD.read_text(encoding='utf-8', errors='ignore')
    for h in SECTION_HEADERS:
        if h not in mem:
            mem += '\n' + h + '\n'

    grouped: dict[str, list[str]] = {h: [] for h in SECTION_HEADERS}
    for p, b in selected:
        h = _classify(b)
        grouped[h].append(f"- {b} (Source: {p.name})")

    stamp = dt.datetime.now(dt.timezone.utc).strftime('%Y-%m-%d')
    append_block = [f"\n## Weekly Synthesis {stamp}\n"]
    for h in SECTION_HEADERS:
        if grouped[h]:
            append_block.append(h)
            append_block.extend(grouped[h][:8])
            append_block.append('')

    with MEMORY_MD.open('a', encoding='utf-8') as f:
        f.write('\n'.join(append_block).rstrip() + '\n')

    with MEMU_QUEUE.open('a', encoding='utf-8') as q:
        q.write(json.dumps({
            'ts': dt.datetime.now(dt.timezone.utc).isoformat(),
            'kind': 'memory_synthesis',
            'path': str(MEMORY_MD),
            'summary_count': len(selected),
            'window_days': days,
        }) + '\n')

    return {'ok': True, 'window_days': days, 'daily_files': len(ranges), 'selected': len(selected), 'memory': str(MEMORY_MD)}


def main() -> int:
    ap = argparse.ArgumentParser(description='File-based memory fabric + memU bridge queue')
    sub = ap.add_subparsers(dest='cmd', required=True)

    a = sub.add_parser('append-daily')
    a.add_argument('--text', required=True)
    a.add_argument('--source', default='chat')
    a.add_argument('--tags', default='')

    sub.add_parser('ensure-heartbeat-state')

    s = sub.add_parser('synthesize-week')
    s.add_argument('--days', type=int, default=7)
    s.add_argument('--max-items', type=int, default=30)

    args = ap.parse_args()

    if args.cmd == 'append-daily':
        out = append_daily(args.text, args.source, args.tags)
    elif args.cmd == 'ensure-heartbeat-state':
        out = ensure_hb_state()
    elif args.cmd == 'synthesize-week':
        out = synthesize_week(args.days, args.max_items)
    else:
        out = {'ok': False}

    print(json.dumps(out, indent=2))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
