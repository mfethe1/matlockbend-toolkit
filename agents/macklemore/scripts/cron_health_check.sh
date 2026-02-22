#!/usr/bin/env bash
# Cron health check for OpenClaw jobs
# Usage: bash agents/macklemore/scripts/cron_health_check.sh
set -euo pipefail

REPORT_FILE="agents/macklemore/cron_health_report.md"
NOW=$(date '+%Y-%m-%d %H:%M')

echo "# Cron Health Check — $NOW" > "$REPORT_FILE"
echo "" >> "$REPORT_FILE"

if ! command -v openclaw >/dev/null 2>&1; then
  echo "⚠️  openclaw CLI not installed" >> "$REPORT_FILE"
  cat "$REPORT_FILE"
  exit 0
fi

tmp=$(mktemp)
openclaw cron list --json | awk 'BEGIN{p=0} /^\{/ {p=1} p{print}' > "$tmp"

python3 - "$tmp" "$REPORT_FILE" <<'PY'
import json, sys, time
p, report = sys.argv[1], sys.argv[2]
with open(p) as f:
    data = json.load(f)
now = int(time.time() * 1000)
jobs = data.get('jobs', [])
issues = []
durations = []
slow_jobs = []
for j in jobs:
    s = j.get('state', {}) or {}
    name = j.get('name', j.get('id', 'unknown'))
    cid = j.get('id', 'unknown')
    ce = int(s.get('consecutiveErrors') or 0)
    last = s.get('lastRunAtMs')
    nxt = s.get('nextRunAtMs')
    overdue = bool(nxt and now > (nxt + 15 * 60 * 1000))
    stale = bool(last and now - last > 6 * 60 * 60 * 1000 and overdue)
    dur = s.get('lastDurationMs')
    if isinstance(dur, (int, float)) and dur >= 0:
        durations.append(int(dur))
        if dur > 60000:
            slow_jobs.append((cid, name, int(dur)))
    if ce > 0 or stale:
        issues.append((cid, name, ce, stale, s.get('lastStatus', 'unknown'), s.get('lastError', '')))

with open(report, 'a') as f:
    f.write('## Summary\n')
    f.write(f"- jobs_total: {len(jobs)}\n")
    avg_duration = int(sum(durations) / len(durations)) if durations else -1
    p95_duration = -1
    if durations:
        s = sorted(durations)
        idx = max(0, min(len(s)-1, int(0.95 * (len(s)-1))))
        p95_duration = s[idx]
    f.write(f"- jobs_with_issues: {len(issues)}\n")
    f.write(f"- avg_last_duration_ms: {avg_duration}\n")
    f.write(f"- p95_last_duration_ms: {p95_duration}\n")
    f.write(f"- slow_jobs_over_60s: {len(slow_jobs)}\n")
    if slow_jobs:
        f.write('## Slow Jobs\n')
        for cid, name, dur in slow_jobs[:10]:
            f.write(f"- {cid} | {name} | lastDurationMs={dur}\n")
    if issues:
        f.write('## Issues\n')
        for cid, name, ce, stale, status, err in issues[:15]:
            f.write(f"- {cid} | {name} | consecutiveErrors={ce} | stale={str(stale).lower()} | lastStatus={status}\n")
            if err:
                f.write(f"  - lastError: {str(err)[:180]}\n")
    else:
        f.write('✅ No cron failures/stale jobs detected\n')
PY

rm -f "$tmp"
echo ""
echo "Cron health check complete. Report: $REPORT_FILE"
cat "$REPORT_FILE"
