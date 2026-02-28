#!/usr/bin/env bash
# Macklemore - Cron Retry Autofix
# Implements the 'cron-retry' skill logic: finds failed network/rate-limit jobs and re-runs them.
# Usage: bash agents/macklemore/scripts/cron_retry_autofix.sh

set -euo pipefail

REPORT_FILE="agents/macklemore/cron_retry_report.md"
NOW=$(date '+%Y-%m-%d %H:%M')

echo "# Cron Retry Report — $NOW" > "$REPORT_FILE"

# Use python to parse cron list and trigger retries
python3 - "$REPORT_FILE" <<'PY'
import json
import subprocess
import sys
import time

report_file = sys.argv[1]

def run_openclaw(args):
    """Run openclaw CLI and return stdout."""
    cmd = ["openclaw"] + args
    result = subprocess.run(cmd, capture_output=True, text=True)
    return result.stdout, result.stderr, result.returncode

def append_report(msg):
    with open(report_file, "a") as f:
        f.write(msg + "\n")

# 1. List jobs
stdout, stderr, code = run_openclaw(["cron", "list", "--json"])
if code != 0:
    append_report(f"❌ Failed to list cron jobs: {stderr}")
    sys.exit(1)

try:
    data = json.loads(stdout)
    jobs = data.get("jobs", [])
except json.JSONDecodeError:
    append_report(f"❌ Failed to parse cron list output")
    sys.exit(1)

# 2. Identify retryable jobs
retryable_patterns = [
    "network request", "connection error", "econnrefused", "etimedout", 
    "enotfound", "sendmessage", "fetch failed", "socket hang up",
    "api rate limit reached", "llm request timed out", "insufficient_quota",
    "failovererror", "gateway error", "upstream error", "cron: job execution timed out",
    "job execution timed out"
]

retried_count = 0

append_report("## Retry Analysis")

for job in jobs:
    jid = job.get("id")
    name = job.get("name", "unknown")
    enabled = job.get("enabled", True)
    state = job.get("state", {})
    last_status = state.get("lastStatus", "").lower()
    last_error = (state.get("lastError") or "").lower()
    last_run = state.get("lastRunAtMs") or 0
    
    # Skip if disabled or not in error
    if not enabled or last_status != "error":
        continue

    # Skip if ran very recently (prevent loops) - 5 min cooldown
    if (time.time() * 1000) - last_run < 300000:
        continue

    # Check error patterns
    is_retryable = any(p in last_error for p in retryable_patterns)
    
    if is_retryable:
        append_report(f"- 🔄 Retrying job '{name}' ({jid}) due to error: {state.get('lastError')}")
        
        # 3. Trigger retry
        r_out, r_err, r_code = run_openclaw(["cron", "run", str(jid)])
        if r_code == 0:
            append_report(f"  ✅ Triggered successfully")
            retried_count += 1
        else:
            append_report(f"  ❌ Retry trigger failed: {r_err}")
    else:
        # Log non-retryable for visibility
        if last_status == "error":
             append_report(f"- ℹ️ Skipped non-network error for '{name}': {state.get('lastError')}")

if retried_count == 0:
    append_report("\n✅ No retryable failed jobs found.")
else:
    append_report(f"\n🚀 Retried {retried_count} jobs.")

PY

cat "$REPORT_FILE"
