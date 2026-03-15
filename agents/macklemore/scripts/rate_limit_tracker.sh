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
# Match: auth profile failure state updated ... reason=rate_limit ... provider=X
rl_pat = re.compile(r'auth profile failure state updated.*?provider=(\S+).*?reason=rate_limit')
# Also match: model fallback ... reason=rate_limit ... provider=X
fb_pat = re.compile(r'model fallback decision.*?reason=rate_limit.*?provider=(\S+)')

hits = defaultdict(list)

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
        for pat in [rl_pat, fb_pat]:
            rl = pat.search(line)
            if rl:
                hits[rl.group(1)].append(ts)
                break

if not hits:
    print(f"✅ No rate-limit hits in last {hours}h")
else:
    print(f"⚠️  Rate-limit bursts (last {hours}h):")
    for provider, times in sorted(hits.items(), key=lambda x: -len(x)):
        count = len(times)
        first = times[0].strftime('%H:%M:%S')
        last = times[-1].strftime('%H:%M:%S')
        if count > 1:
            gaps = [(times[i+1]-times[i]).total_seconds() for i in range(len(times)-1)]
            avg_gap = sum(gaps)/len(gaps)
            print(f"  {provider}: {count} hits | {first}→{last} UTC | avg gap {avg_gap:.0f}s")
        else:
            print(f"  {provider}: {count} hit | {first} UTC")
PYEOF
