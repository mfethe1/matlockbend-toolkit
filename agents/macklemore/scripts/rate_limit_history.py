#!/usr/bin/env python3
"""Append today's rate-limit summary to a JSON history file for trend tracking.
Includes hourly bucket breakdown so peak-hour patterns are visible.
"""
import json, re, sys
from datetime import datetime, timezone, timedelta
from collections import defaultdict
from pathlib import Path

LOGFILE = Path.home() / '.openclaw/logs/gateway.err.log'
HISTORY_FILE = Path.home() / 'openclaw-shared/workspace/agents/macklemore/rate_limit_history.json'

now_utc = datetime.now(timezone.utc)
today_utc = now_utc.strftime('%Y-%m-%d')
cutoff = now_utc - timedelta(hours=24)
ts_pat = re.compile(r'(\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}[\.\d]*)([+-]\d{2}:\d{2}|Z)')
rl_pat = re.compile(r'auth profile failure state updated.*?provider=(\S+).*?reason=rate_limit')
fb_pat = re.compile(r'model fallback decision.*?reason=rate_limit.*?next=(\S+)')

hits = defaultdict(int)
fallbacks = defaultdict(set)
hourly_buckets = defaultdict(int)  # hour -> count (today UTC only)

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
            # Count actual rate-limit events (auth profile failure = real hit)
            provider = rl.group(1).split('/')[0]
            hits[provider] += 1
            # Only bucket hours that fall on today's UTC date
            if ts.strftime('%Y-%m-%d') == today_utc:
                hourly_buckets[ts.strftime('%Y-%m-%dT%H')] += 1
            continue
        fb = fb_pat.search(line)
        if fb:
            # Track fallback targets only — do NOT add to hits (same event, different log line)
            req = re.search(r'requested=(\S+)', line)
            if req:
                provider = req.group(1).split('/')[0]
                fallbacks[provider].add(fb.group(1))

# Load existing history
history = []
if HISTORY_FILE.exists():
    with open(HISTORY_FILE) as f:
        history = json.load(f)

today = datetime.now(timezone.utc).strftime('%Y-%m-%d')
entry = {
    'date': today,
    'hits': dict(hits),
    'fallback_targets': {k: list(v) for k, v in fallbacks.items()},
    'total': sum(hits.values()),
    'hourly_buckets': dict(hourly_buckets),   # NEW
    'recorded_at': datetime.now(timezone.utc).isoformat()
}
history = [e for e in history if e['date'] != today]
history.append(entry)
history = sorted(history, key=lambda x: x['date'])[-30:]

with open(HISTORY_FILE, 'w') as f:
    json.dump(history, f, indent=2)

print(f"✅ Rate-limit history updated: {today} | total={entry['total']} | providers={list(hits.keys())}")

# Show trend (last 5 days)
if len(history) >= 2:
    print("📊 Trend (last 5 days):")
    for e in history[-5:]:
        print(f"  {e['date']}: {e['total']} hits | {e['hits']}")

# Show peak hours for today
if hourly_buckets:
    peak = max(hourly_buckets, key=hourly_buckets.get)
    peak_val = hourly_buckets[peak]
    top3 = sorted(hourly_buckets.items(), key=lambda x: x[1], reverse=True)[:3]
    print(f"🕐 Peak hour: {peak}Z ({peak_val} hits) | Top3: {top3}")
    # Warn if a single hour accounts for >30% of day's hits
    if entry['total'] > 0 and peak_val / entry['total'] > 0.3:
        print(f"⚠️  HOUR SPIKE: {peak_val}/{entry['total']} ({100*peak_val//entry['total']}%) in one hour — consider staggering cron jobs")

# Daily trend alert
DAILY_WARN_THRESHOLD = 50
TELEGRAM_CHAT_ID = "-1003259411852"

def send_telegram_alert(text: str):
    """Send a concise alert to Macklemore's Telegram channel via openclaw CLI."""
    import subprocess
    result = subprocess.run(
        ["openclaw", "message", "send",
         "--channel", "telegram",
         "--target", TELEGRAM_CHAT_ID,
         "--message", text],
        capture_output=True, timeout=15
    )
    if result.returncode != 0:
        raise RuntimeError(result.stderr.decode()[:200])

_alert_sent = False
if len(history) >= 2 and entry['total'] >= DAILY_WARN_THRESHOLD:
    yesterday_entry = None
    for e in reversed(history[:-1]):
        if e['date'] != today:
            yesterday_entry = e
            break
    if yesterday_entry:
        yesterday_total = yesterday_entry.get('total', 0)
        if yesterday_total > 0 and entry['total'] >= yesterday_total * 1.5:
            msg = f"⚠️  TREND ALERT: rate limits spiking {yesterday_total}→{entry['total']} ({today})"
            print(msg)
            try:
                send_telegram_alert(f"🚨 <b>Rate Limit Spike</b>: {yesterday_total}→{entry['total']} today ({today})\nProviders: {dict(hits)}\nPeak hour: {peak}Z ({peak_val} hits)")
                _alert_sent = True
            except Exception as e:
                print(f"  (telegram alert failed: {e})")
    else:
        msg = f"⚠️  TREND ALERT: {entry['total']} rate limits today (threshold: {DAILY_WARN_THRESHOLD})"
        print(msg)
        if not _alert_sent:
            try:
                send_telegram_alert(f"⚠️ <b>Rate Limit Warning</b>: {entry['total']} hits today ({today}) — above threshold {DAILY_WARN_THRESHOLD}\nProviders: {dict(hits)}")
            except Exception as e:
                print(f"  (telegram alert failed: {e})")
