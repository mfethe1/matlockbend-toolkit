#!/usr/bin/env bash
# Macklemore - Generate infra_status.json
# Usage: bash agents/macklemore/scripts/generate_status_json.sh
set -euo pipefail

WORKSPACE="/Users/mfethe/openclaw-shared/workspace"
REPORT="$WORKSPACE/agents/macklemore/pulse_report.md"
JSON_OUT="$WORKSPACE/agents/macklemore/infra_status.json"

if [ ! -f "$REPORT" ]; then
  echo "{\"error\": \"pulse_report.md not found\"}" > "$JSON_OUT"
  exit 1
fi

# Run gateway log analyzer
python3 "$WORKSPACE/agents/macklemore/scripts/gateway_log_analyzer.py" --json > "$WORKSPACE/agents/macklemore/gateway_errors.json" 2>/dev/null || echo "[]" > "$WORKSPACE/agents/macklemore/gateway_errors.json"

# Extract values from pulse_report.md
DISK_PCT=$(grep -oE 'Root disk at [0-9]+' "$REPORT" | grep -oE '[0-9]+' || echo "null")
FREE_PAGES=$(grep -oE 'Free pages: [0-9]+' "$REPORT" | grep -oE '[0-9]+' || echo "null")
GATEWAY=$(grep -q "✅ OpenClaw process running" "$REPORT" && echo "true" || echo "false")
EDRIVE=$(grep -q "✅ EDrive mounted" "$REPORT" && echo "true" || echo "false")
MEMU_HEALTHY=$(grep -q "✅ Health endpoint OK" "$WORKSPACE/agents/macklemore/memu_health_report.md" 2>/dev/null && echo "true" || echo "false")
MEMU_AUTH_EXPECTED_ENDPOINTS=3
if [ -f "$WORKSPACE/agents/macklemore/memu_health_report.md" ]; then
  MEMU_AUTH_OK_COUNT=$(grep -c "enforces auth" "$WORKSPACE/agents/macklemore/memu_health_report.md" || true)
else
  MEMU_AUTH_OK_COUNT=0
fi
MEMU_AUTH_ENFORCED=$( [ "$MEMU_AUTH_OK_COUNT" -ge "$MEMU_AUTH_EXPECTED_ENDPOINTS" ] && ! grep -q "allowed unauthenticated access" "$WORKSPACE/agents/macklemore/memu_health_report.md" 2>/dev/null && echo "true" || echo "false")
MEMU_AUTH_PARTIAL_DEGRADED=$( [ "$MEMU_AUTH_OK_COUNT" -gt 0 ] && [ "$MEMU_AUTH_OK_COUNT" -lt "$MEMU_AUTH_EXPECTED_ENDPOINTS" ] && echo "true" || echo "false")
MEMU_LATENCY_MS=$(grep -oE 'latency=([0-9]+)ms' "$WORKSPACE/agents/macklemore/memu_health_report.md" 2>/dev/null | head -n1 | grep -oE '[0-9]+' || echo "null")
MEMU_LATENCY_DEGRADED=$( [ "${MEMU_LATENCY_MS:-0}" != "null" ] && [ "${MEMU_LATENCY_MS:-0}" -ge 250 ] && echo "true" || echo "false")
CRON_JOBS_TOTAL=$(grep -oE 'jobs_enabled: [0-9]+' "$WORKSPACE/agents/macklemore/cron_health_report.md" 2>/dev/null | head -n1 | grep -oE '[0-9]+' || echo "null")
CRON_ISSUES=$(grep -oE 'jobs_with_issues: [0-9]+' "$WORKSPACE/agents/macklemore/cron_health_report.md" 2>/dev/null | head -n1 | grep -oE '[0-9]+' || echo "null")
CRON_AVG_DURATION_MS=$(grep -oE 'avg_last_duration_ms: -?[0-9]+' "$WORKSPACE/agents/macklemore/cron_health_report.md" 2>/dev/null | head -n1 | sed -E 's/.*: *(-?[0-9]+).*/\1/' || echo "null")
CRON_P95_DURATION_MS=$(grep -oE 'p95_last_duration_ms: -?[0-9]+' "$WORKSPACE/agents/macklemore/cron_health_report.md" 2>/dev/null | head -n1 | sed -E 's/.*: *(-?[0-9]+).*/\1/' || echo "null")
CRON_SLOW_JOBS=$(grep -oE 'slow_jobs_over_60s: [0-9]+' "$WORKSPACE/agents/macklemore/cron_health_report.md" 2>/dev/null | head -n1 | sed -E 's/.*: *([0-9]+).*/\1/' || echo "null")
# Degraded only if slow-job count is growing OR there are actual job failures (not just long research tasks)
CRON_PERF_DEGRADED=$(python3 -c "
slow=${CRON_SLOW_JOBS:-0}
prev=${PREV_CRON_SLOW:--1}
issues=${CRON_ISSUES:-0}
# Flag degraded only if: failures exist OR slow count increased by >=3 from last run
increasing = (prev >= 0 and slow > prev + 2)
has_issues = (issues is not None and str(issues).isdigit() and int(str(issues)) > 0)
print('true' if (increasing or has_issues) else 'false')
" 2>/dev/null || echo "false")
CRON_MAX_SLOW_JOB_MS=$(grep -oE 'max_slow_job_ms: [0-9]+' "$WORKSPACE/agents/macklemore/cron_health_report.md" 2>/dev/null | head -n1 | grep -oE '[0-9]+' || echo "null")
PREV_CRON_SLOW=$(grep -oE '"cron_slow_jobs_over_60s": [0-9]+' "$JSON_OUT" 2>/dev/null | head -n1 | sed -E 's/.*: *([0-9]+).*/\1/' || echo "-1")
CRON_SLOW_JOBS_INCREASING=$( [ "${CRON_SLOW_JOBS:-0}" != "null" ] && [ "$PREV_CRON_SLOW" -ge 0 ] && [ "${CRON_SLOW_JOBS:-0}" -gt "$PREV_CRON_SLOW" ] && echo "true" || echo "false")

# Extract top 5 slow jobs as JSON array from cron_health_report.md
CRON_TOP_SLOW_JOBS=$(python3 - <<'PYEOF'
import re, json
try:
    with open("/Users/mfethe/openclaw-shared/workspace/agents/macklemore/cron_health_report.md") as f:
        content = f.read()
    m = re.search(r"## Slow Job Breakdown.*?\n((?:- \d+s  .+\n){1,5})", content, re.DOTALL)
    if m:
        entries = []
        for line in m.group(1).strip().split("\n")[:5]:
            parts = line.lstrip("- ").split("s  ", 1)
            if len(parts) == 2:
                entries.append({"secs": int(parts[0]), "name": parts[1].strip()})
        print(json.dumps(entries))
    else:
        print("[]")
except Exception as e:
    print("[]")
PYEOF
)

cat <<EOF > "$JSON_OUT"
{
  "timestamp": "$(date -u +'%Y-%m-%dT%H:%M:%SZ')",
  "disk_percent": ${DISK_PCT:-null},
  "memory_free_pages": ${FREE_PAGES:-null},
  "gateway_running": $GATEWAY,
  "edrive_mounted": $EDRIVE,
  "memu_health_ok": $MEMU_HEALTHY,
  "memu_auth_enforced": $MEMU_AUTH_ENFORCED,
  "memu_auth_ok_endpoints": ${MEMU_AUTH_OK_COUNT:-0},
  "memu_auth_expected_endpoints": ${MEMU_AUTH_EXPECTED_ENDPOINTS:-3},
  "memu_auth_partial_degraded": ${MEMU_AUTH_PARTIAL_DEGRADED},
  "memu_latency_ms": ${MEMU_LATENCY_MS:-null},
  "memu_latency_degraded": ${MEMU_LATENCY_DEGRADED},
  "cron_jobs_total": ${CRON_JOBS_TOTAL:-null},
  "cron_jobs_with_issues": ${CRON_ISSUES:-null},
  "cron_avg_last_duration_ms": ${CRON_AVG_DURATION_MS:-null},
  "cron_p95_last_duration_ms": ${CRON_P95_DURATION_MS:-null},
  "cron_slow_jobs_over_60s": ${CRON_SLOW_JOBS:-null},
  "cron_max_slow_job_ms": ${CRON_MAX_SLOW_JOB_MS:-null},
  "cron_slow_jobs_increasing": ${CRON_SLOW_JOBS_INCREASING},
  "cron_performance_degraded": ${CRON_PERF_DEGRADED},
  "cron_top_slow_jobs": ${CRON_TOP_SLOW_JOBS},
  "gateway_recent_errors": $(cat "$WORKSPACE/agents/macklemore/gateway_errors.json")
}
