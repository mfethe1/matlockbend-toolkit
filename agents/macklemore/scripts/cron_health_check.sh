#!/usr/bin/env bash
# Cron health check for OpenClaw jobs (file-based, non-interactive-safe)
set -euo pipefail

REPORT_FILE="agents/macklemore/cron_health_report.md"
CRON_FILE="$HOME/.openclaw/cron/jobs.json"
NOW=$(date '+%Y-%m-%d %H:%M')

echo "# Cron Health Check — $NOW" > "$REPORT_FILE"
echo "" >> "$REPORT_FILE"

if [ ! -f "$CRON_FILE" ]; then
  echo "⚠️ cron state file missing: $CRON_FILE" >> "$REPORT_FILE"
  cat "$REPORT_FILE"
  exit 0
fi

python3 - "$CRON_FILE" "$REPORT_FILE" <<'PY'
import json, re, sys, time
cron_file, report = sys.argv[1], sys.argv[2]
now = int(time.time() * 1000)

with open(cron_file) as f:
    data = json.load(f)

jobs = [j for j in data.get("jobs", []) if j.get("enabled", True)]
issues = []
model_issues = []
running = 0
model_pattern = re.compile(r"^[a-z0-9-]+/[A-Za-z0-9._-]+$")

for j in jobs:
    st = j.get("state", {}) or {}
    name = j.get("name", j.get("id", "unknown"))
    jid = j.get("id", "unknown")
    status = (st.get("lastStatus") or "unknown").lower()
    ce = int(st.get("consecutiveErrors") or 0)
    next_ms = st.get("nextRunAtMs")
    last_ms = st.get("lastRunAtMs")
    is_running = st.get("runningAtMs") is not None
    if is_running:
        running += 1

    stale = bool(next_ms and now > next_ms + 15 * 60 * 1000 and not is_running)
    failed = ce > 0 or status in ("error", "failed")
    never_ran = last_ms is None and next_ms is None

    payload = j.get("payload", {}) or {}
    model = payload.get("model")
    if model and not model_pattern.match(str(model).strip()):
        model_issues.append((jid, name, str(model)))

    if failed or stale or never_ran:
        issues.append((jid, name, status, ce, stale, never_ran))

with open(report, "a") as out:
    out.write("## Summary\n")
    out.write("- parser_mode: jobs.json\n")
    out.write(f"- jobs_enabled: {len(jobs)}\n")
    out.write(f"- jobs_running_now: {running}\n")
    out.write(f"- jobs_with_issues: {len(issues)}\n")
    out.write(f"- jobs_with_invalid_model_refs: {len(model_issues)}\n")
    if issues:
        out.write("## Issues\n")
        for jid, name, status, ce, stale, never_ran in issues[:20]:
            out.write(f"- {jid} | {name} | status={status} | consecutiveErrors={ce} | stale={str(stale).lower()} | neverRan={str(never_ran).lower()}\n")
    else:
        out.write("✅ No cron failures/stale jobs detected\n")

    if model_issues:
        out.write("## Invalid Model Refs\n")
        for jid, name, model in model_issues[:20]:
            out.write(f"- {jid} | {name} | model={model}\n")
PY

echo "Cron health check complete. Report: $REPORT_FILE"
cat "$REPORT_FILE"
