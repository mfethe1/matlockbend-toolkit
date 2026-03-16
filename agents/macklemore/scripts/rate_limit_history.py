#!/usr/bin/env python3
"""Append today's rate-limit summary to a JSON history file for trend tracking."""
import json, re, sys
from datetime import datetime, timezone, timedelta
from collections import defaultdict
from pathlib import Path

LOGFILE = Path.home() / '.openclaw/logs/gateway.err.log'
HISTORY_FILE = Path.home() / 'openclaw-shared/workspace/agents/macklemore/rate_limit_history.json'

cutoff = datetime.now(timezone.utc) - timedelta(hours=24)
ts_pat = re.compile(r'(\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}[\.\d]*)([+-]\d{2}:\d{2}|Z)')
rl_pat = re.compile(r'auth profile failure state updated.*?provider=(\S+).*?reason=rate_limit')
fb_pat = re.compile(r'model fallback decision.*?reason=rate_limit.*?next=(\S+)')

hits = defaultdict(int)
fallbacks = defaultdict(set)

with open(LOGFILE) as f:
    for line in f:
        m = ts_pat.match(line)
        if not m: continue
        try:
            ts_str = m.group(1) + ('+00:00' if m.group(2)=='Z' else m.group(2))
            ts = datetime.fromisoformat(ts_str).astimezone(timezone.utc)
            if ts < cutoff: continue
        except: continue
        rl = rl_pat.search(line)
        if rl:
            provider = rl.group(1).split('/')[0]
            hits[provider] += 1
            continue
        fb = fb_pat.search(line)
        if fb:
            # find requested model
            req = re.search(r'requested=(\S+)', line)
            if req:
                provider = req.group(1).split('/')[0]
                hits[provider] += 1
                fallbacks[provider].add(fb.group(1))

# Load existing history
history = []
if HISTORY_FILE.exists():
    with open(HISTORY_FILE) as f:
        history = json.load(f)

today = datetime.now(timezone.utc).strftime('%Y-%m-%d')
# Update or append today's entry
entry = {
    'date': today,
    'hits': dict(hits),
    'fallback_targets': {k: list(v) for k, v in fallbacks.items()},
    'total': sum(hits.values()),
    'recorded_at': datetime.now(timezone.utc).isoformat()
}
# Replace today's entry if exists
history = [e for e in history if e['date'] != today]
history.append(entry)
# Keep last 30 days
history = sorted(history, key=lambda x: x['date'])[-30:]

with open(HISTORY_FILE, 'w') as f:
    json.dump(history, f, indent=2)

print(f"✅ Rate-limit history updated: {today} | total={entry['total']} | providers={list(hits.keys())}")

# Show trend (last 5 days)
if len(history) >= 2:
    print("📊 Trend (last 5 days):")
    for e in history[-5:]:
        print(f"  {e['date']}: {e['total']} hits | {e['hits']}")

# Daily trend alert: if today's total exceeds threshold and doubled vs yesterday
DAILY_WARN_THRESHOLD = 50
if len(history) >= 2 and entry['total'] >= DAILY_WARN_THRESHOLD:
    yesterday_entry = history[-2] if history[-2]['date'] != today else (history[-3] if len(history) >= 3 else None)
    if yesterday_entry:
        yesterday_total = yesterday_entry.get('total', 0)
        if yesterday_total > 0 and entry['total'] >= yesterday_total * 1.5:
            print(f"⚠️  TREND ALERT: rate limits spiking {yesterday_total}→{entry['total']} ({today})")
        elif yesterday_total == 0:
            print(f"⚠️  TREND ALERT: {entry['total']} rate limits today (threshold: {DAILY_WARN_THRESHOLD})")
    else:
        print(f"⚠️  TREND ALERT: {entry['total']} rate limits today (threshold: {DAILY_WARN_THRESHOLD})")
