#!/usr/bin/env bash
# rate_limit_tracker.sh — Track rate-limit bursts by provider in last N hours
# Usage: bash rate_limit_tracker.sh [--hours 2]

set -euo pipefail

LOGFILE="${HOME}/.openclaw/logs/gateway.err.log"
HOURS=2

while [[ $# -gt 0 ]]; do
  case "$1" in
    --hours) HOURS="$2"; shift ;;
  esac
  shift
done

[[ ! -f "$LOGFILE" ]] && { echo "SKIP: log not found"; exit 0; }

python3 - <<PYEOF
import re
from datetime import datetime, timezone, timedelta
from collections import defaultdict

logfile = "$LOGFILE"
hours = $HOURS
cutoff = datetime.now(timezone.utc) - timedelta(hours=hours)

ts_pat = re.compile(r'(\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}\.\d+([+-]\d{2}:\d{2}))')
rl_pat = re.compile(r'auth profile failure state updated.*?provider=(\S+).*?reason=rate_limit.*?window=(\S+)')
fb_pat = re.compile(r'model fallback decision.*?requested=(\S+).*?reason=rate_limit')
next_pat = re.compile(r'model fallback decision.*?reason=rate_limit.*?next=(\S+)')

hits = defaultdict(list)
fallback_chain = defaultdict(set)
cooldown_windows = {}

def normalize(p):
    """Strip model suffix so openai-codex and openai-codex/gpt-5.4 merge."""
    return p.split('/')[0] if '/' in p else p

with open(logfile) as f:
    for line in f:
        m = ts_pat.match(line)
        if not m:
            continue
        try:
            ts = datetime.fromisoformat(m.group(1)).astimezone(timezone.utc)
            if ts < cutoff:
                continue
        except Exception:
            continue
        rl = rl_pat.search(line)
        if rl:
            provider, window = normalize(rl.group(1)), rl.group(2)
            hits[provider].append(ts)
            cooldown_windows[provider] = window
            continue
        fb = fb_pat.search(line)
        if fb:
            provider = normalize(fb.group(1))
            hits[provider].append(ts)
            nxt = next_pat.search(line)
            if nxt:
                fallback_chain[provider].add(nxt.group(1))

if not hits:
    print(f"✅ No rate-limit hits in last {hours}h")
else:
    print(f"⚠️  Rate-limit bursts (last {hours}h):")
    for provider, times in sorted(hits.items(), key=lambda x: -len(x)):
        count = len(times)
        first = times[0].strftime('%H:%M:%S')
        last = times[-1].strftime('%H:%M:%S')
        window = cooldown_windows.get(provider, 'unknown')
        chain = ', '.join(sorted(fallback_chain.get(provider, set()))) or 'none'
        rate = count / hours
        severity = "🔴 HIGH" if rate > 3 else "🟡 MED" if rate > 1 else "🟢 LOW"
        if count > 1:
            gaps = [(times[i+1]-times[i]).total_seconds() for i in range(len(times)-1)]
            avg_gap = sum(gaps)/len(gaps)
            print(f"  {severity} {provider}: {count} hits | {first}→{last} UTC | avg gap {avg_gap:.0f}s | cooldown={window} | fallback→{chain}")
        else:
            print(f"  {severity} {provider}: {count} hit | {first} UTC | cooldown={window} | fallback→{chain}")
    print(f"\n  Tip: run with --hours 24 for full-day view")
PYEOF
