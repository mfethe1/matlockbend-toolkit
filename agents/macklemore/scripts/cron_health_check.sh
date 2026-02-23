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
if ! python3 - "$tmp" <<'PY'
import subprocess, sys
out_path = sys.argv[1]
try:
    proc = subprocess.run(["openclaw", "cron", "list", "--json"], capture_output=True, text=True, timeout=20)
except subprocess.TimeoutExpired:
    print("timeout", file=sys.stderr)
    sys.exit(2)
if proc.returncode != 0:
    sys.stderr.write(proc.stderr[-500:])
    sys.exit(proc.returncode)
out = proc.stdout
start = out.find('{')
if start == -1:
    print("json_start_not_found", file=sys.stderr)
    sys.exit(3)
with open(out_path, 'w') as f:
    f.write(out[start:])
PY
then
  echo "⚠️ openclaw cron list failed/timed out (20s)" >> "$REPORT_FILE"
  echo "" >> "$REPORT_FILE"
  cat "$REPORT_FILE"
  rm -f "$tmp"
  exit 0
fi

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
    payload = j.get('payload', {}) or {}
    name = j.get('name', j.get('id', 'unknown'))
    cid = j.get('id', 'unknown')
    ce = int(s.get('consecutiveErrors') or 0)
    last = s.get('lastRunAtMs')
    nxt = s.get('nextRunAtMs')
    overdue = bool(nxt and now > (nxt + 15 * 60 * 1000))
    stale = bool(last and now - last > 6 * 60 * 60 * 1000 and overdue)
    dur = s.get('lastDurationMs')
    timeout_s = payload.get('timeoutSeconds')
    timeout_ms = None
    if isinstance(timeout_s, (int, float)) and timeout_s > 0:
        timeout_ms = int(timeout_s * 1000)

    if isinstance(dur, (int, float)) and dur >= 0:
        dur = int(dur)
        durations.append(dur)
        if dur > 60000:
            utilization = None
            if timeout_ms:
                utilization = round((dur / timeout_ms) * 100, 1)
            slow_jobs.append((cid, name, dur, timeout_ms, utilization))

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
        for cid, name, dur, timeout_ms, util in slow_jobs[:10]:
            line = f"- {cid} | {name} | lastDurationMs={dur}"
            if timeout_ms:
                line += f" | timeoutMs={timeout_ms}"
            if util is not None:
                line += f" | timeoutUtilizationPct={util}"
            f.write(line + '\n')

        high_util = [x for x in slow_jobs if x[4] is not None and x[4] >= 80]
        chronic_slow = [x for x in slow_jobs if x[2] >= max(90000, p95_duration)]
        f.write('## Slow-Path Triage\n')
        f.write(f"- high_timeout_utilization_jobs(>=80%): {len(high_util)}\n")
        f.write(f"- chronic_slow_jobs(>=max(90s,p95)): {len(chronic_slow)}\n")
        if high_util:
            f.write('- recommendation: increase timeoutSeconds and reduce prompt size for these jobs.\n')
        elif chronic_slow:
            f.write('- recommendation: move heavy work to spawned sub-agent and keep cron payload minimal.\n')
        else:
            f.write('- recommendation: monitor only; no immediate mitigation needed.\n')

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
