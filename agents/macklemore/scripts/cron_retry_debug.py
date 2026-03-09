import json
import subprocess
import sys
import time
import os

print("Starting cron_retry_debug.py...", file=sys.stderr)

try:
    report_file = sys.argv[1]
    print(f"Report file: {report_file}", file=sys.stderr)
except IndexError:
    print("Usage: python3 script.py <report_file>", file=sys.stderr)
    sys.exit(1)

def append_report(msg):
    try:
        with open(report_file, "a") as f:
            f.write(msg + "\n")
        print(f"Appended: {msg[:50]}...", file=sys.stderr)
    except Exception as e:
        print(f"Failed to append report: {e}", file=sys.stderr)

CRON_RETRY_TIMEOUT_MS = int(os.environ.get("CRON_RETRY_TIMEOUT_MS", "120000"))


def run_openclaw(args):
    """Run openclaw CLI and return stdout."""
    # Use explicit path
    cmd = ["/opt/homebrew/bin/openclaw"] + args
    print(f"Running: {' '.join(cmd)}", file=sys.stderr)
    try:
        result = subprocess.run(cmd, capture_output=True, text=True)
        return result.stdout, result.stderr, result.returncode
    except FileNotFoundError:
        return "", "Command not found: /opt/homebrew/bin/openclaw", 1
    except Exception as e:
        return "", str(e), 1

# 1. List jobs
try:
    stdout, stderr, code = run_openclaw(["cron", "list", "--json"])
    if code != 0:
        append_report(f"❌ Failed to list cron jobs (code {code}): {stderr}")
        sys.exit(1)

    # Try to find JSON start
    json_start = stdout.find('{')
    if json_start != -1:
        stdout = stdout[json_start:]
    
    try:
        data = json.loads(stdout)
        jobs = data.get("jobs", [])
    except json.JSONDecodeError as e:
        append_report(f"❌ Failed to parse cron list output: {e}. Output: {stdout[:100]}...")
        sys.exit(1)

    # 2. Identify retryable jobs
    retryable_patterns = [
        "network request", "connection error", "econnrefused", "etimedout",
        "enotfound", "sendmessage", "fetch failed", "socket hang up",
        "api rate limit reached", "llm request timed out", "insufficient_quota",
        "failovererror", "gateway error", "upstream error", "cron: job execution timed out",
        "job execution timed out", "message failed", "delivery failed", "http 429", "too many requests"
    ]
    non_retryable_patterns = [
        "chat not found", "unauthorized", "forbidden", "invalid api key",
        "permission denied", "not configured", "unknown channel"
    ]

    retried_count = 0
    retry_attempts = 0
    retry_failures = 0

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
        has_retryable_signal = any(p in last_error for p in retryable_patterns)
        has_non_retryable_signal = any(p in last_error for p in non_retryable_patterns)
        is_retryable = has_retryable_signal and not has_non_retryable_signal
        
        if is_retryable:
            append_report(f"- 🔄 Retrying job '{name}' ({jid}) due to error: {state.get('lastError')}")
            retry_attempts += 1

            # 3. Trigger retry
            r_out, r_err, r_code = run_openclaw(["cron", "run", "--timeout", str(CRON_RETRY_TIMEOUT_MS), str(jid)])
            if r_code == 0:
                append_report(f"  ✅ Triggered successfully")
                retried_count += 1
            else:
                append_report(f"  ❌ Retry trigger failed: {r_err}")
                retry_failures += 1
        else:
            # Log non-retryable for visibility
            if last_status == "error":
                 append_report(f"- ℹ️ Skipped non-network error for '{name}': {state.get('lastError')}")

    if retry_attempts == 0:
        append_report("\n✅ No retryable failed jobs found.")
    else:
        append_report(f"\n📊 Retry summary: attempts={retry_attempts}, succeeded={retried_count}, failed={retry_failures}")

except Exception as e:
    append_report(f"❌ Critical script failure: {e}")
    sys.exit(1)
