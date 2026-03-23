import json
import subprocess
import sys
import time
import os
from pathlib import Path
import re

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
CRON_RETRY_TIMEOUT_SLOW_MS = int(os.environ.get("CRON_RETRY_TIMEOUT_SLOW_MS", "600000"))
BASE_RATE_LIMIT_COOLDOWN_SEC = int(os.environ.get("CRON_RATE_LIMIT_COOLDOWN_SEC", "900"))
MAX_RATE_LIMIT_COOLDOWN_SEC = int(os.environ.get("CRON_MAX_RATE_LIMIT_COOLDOWN_SEC", "3600"))
BASE_TIMEOUT_COOLDOWN_SEC = int(os.environ.get("CRON_TIMEOUT_COOLDOWN_SEC", "3600"))
MAX_TIMEOUT_COOLDOWN_SEC = int(os.environ.get("CRON_MAX_TIMEOUT_COOLDOWN_SEC", "21600"))
MAX_RETRIES_PER_RUN = int(os.environ.get("CRON_MAX_RETRIES_PER_RUN", "4"))
MIN_RETRY_INTERVAL_SEC = int(os.environ.get("CRON_MIN_RETRY_INTERVAL_SEC", "1800"))
COOLDOWN_STATE_PATH = Path(
    os.environ.get(
        "CRON_RETRY_COOLDOWN_STATE",
        "/Users/mfethe/openclaw-shared/workspace/agents/macklemore/.cron_retry_cooldowns.json",
    )
)


def run_openclaw(args):
    """Run openclaw CLI and return stdout."""
    cmd = ["/opt/homebrew/bin/openclaw"] + args
    print(f"Running: {' '.join(cmd)}", file=sys.stderr)
    try:
        result = subprocess.run(cmd, capture_output=True, text=True)
        return result.stdout, result.stderr, result.returncode
    except FileNotFoundError:
        return "", "Command not found: /opt/homebrew/bin/openclaw", 1
    except Exception as e:
        return "", str(e), 1


def load_cooldowns():
    try:
        if COOLDOWN_STATE_PATH.exists():
            return json.loads(COOLDOWN_STATE_PATH.read_text())
    except Exception as e:
        append_report(f"- ⚠️ Could not read cooldown state: {e}")
    return {}


def save_cooldowns(state):
    try:
        COOLDOWN_STATE_PATH.parent.mkdir(parents=True, exist_ok=True)
        tmp = COOLDOWN_STATE_PATH.with_suffix(".tmp")
        tmp.write_text(json.dumps(state, indent=2, sort_keys=True))
        tmp.replace(COOLDOWN_STATE_PATH)
    except Exception as e:
        append_report(f"- ⚠️ Could not persist cooldown state: {e}")


ROSIE_MESSAGE_EDIT_GUARD = """You are Rosie (Agent C, Growth/Research/Analytics).
MISSION: Run one useful self-improvement loop in read-only mode.
Core workflow: repair memU issues, inspect outreach health, then run one concrete action and verify it with evidence.
NO EDIT TOOLS unless you have exact old/new blocks and zero ambiguity.
If an edit mismatch happens, report the file/path and move on without repeated retries."""

ROSIE_EDIT_FAIL_LIMIT = int(os.environ.get("CRON_ROSIE_EDIT_FAIL_LIMIT", "1"))


def is_rate_limited_error(err_text):
    low = (err_text or "").lower()
    patterns = [
        "api rate limit reached",
        "http 429",
        "too many requests",
        "rate limit",
        "insufficient_quota",
    ]
    return any(p in low for p in patterns)


def next_rate_limit_cooldown_sec(previous_count):
    # 15m, 30m, 60m (cap)
    return min(BASE_RATE_LIMIT_COOLDOWN_SEC * (2 ** max(previous_count - 1, 0)), MAX_RATE_LIMIT_COOLDOWN_SEC)


def is_timeout_error(err_text):
    low = (err_text or "").lower()
    return "timed out" in low or "timeout" in low


def next_timeout_cooldown_sec(previous_count, job_name):
    # Back off retries for heavy timeout-prone jobs: 1h,2h,4h,6h(cap), doubled again for weekly jobs.
    base = BASE_TIMEOUT_COOLDOWN_SEC * (2 ** max(previous_count - 1, 0))
    if "weekly" in (job_name or "").lower():
        base *= 2
    return min(base, MAX_TIMEOUT_COOLDOWN_SEC)


def select_retry_timeout_ms(last_error_text, job_name):
    text = f"{(last_error_text or '').lower()} {(job_name or '').lower()}"
    slow_markers = [
        "job execution timed out",
        "llm request timed out",
        "weekly",
        "end-to-end",
        "e2e",
        "pressure test",
        "pm review",
    ]
    return CRON_RETRY_TIMEOUT_SLOW_MS if any(m in text for m in slow_markers) else CRON_RETRY_TIMEOUT_MS


try:
    stdout, stderr, code = run_openclaw(["cron", "list", "--json"])
    if code != 0:
        append_report(f"❌ Failed to list cron jobs (code {code}): {stderr}")
        sys.exit(1)

    json_start = stdout.find('{')
    if json_start != -1:
        stdout = stdout[json_start:]

    try:
        data = json.loads(stdout)
        jobs = data.get("jobs", [])
        jobs.sort(key=lambda j: int((j.get("state") or {}).get("consecutiveErrors", 0) or 0), reverse=True)
    except json.JSONDecodeError as e:
        append_report(f"❌ Failed to parse cron list output: {e}. Output: {stdout[:100]}...")
        sys.exit(1)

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
    skipped_rate_limit_cooldown = 0
    skipped_timeout_cooldown = 0
    now_ms = int(time.time() * 1000)
    now_sec = int(time.time())

    cooldowns = load_cooldowns()

    append_report("## Retry Analysis")

    for job in jobs:
        jid = job.get("id")
        name = job.get("name", "unknown")
        enabled = job.get("enabled", True)
        state = job.get("state", {})
        last_status = state.get("lastStatus", "").lower()
        raw_last_error = state.get("lastError") or ""
        last_error = raw_last_error.lower()
        last_run = state.get("lastRunAtMs") or 0

        if not enabled or last_status != "error":
            continue

        if now_ms - last_run < 300000:
            continue

        has_retryable_signal = any(p in last_error for p in retryable_patterns)
        has_non_retryable_signal = any(p in last_error for p in non_retryable_patterns)
        is_retryable = has_retryable_signal and not has_non_retryable_signal

        if not is_retryable:
            append_report(f"- ℹ️ Skipped non-network error for '{name}': {raw_last_error}")

            entry = cooldowns.setdefault(jid, {})
            nonretry = entry.get("nonretry", {})
            nonretry_count = int(nonretry.get('count', 0)) + 1
            nonretry['count'] = nonretry_count
            nonretry['lastError'] = raw_last_error
            nonretry['lastSeenMs'] = now_ms
            entry['nonretry'] = nonretry

            # Special handling: Rosie self-improvement occasionally fails due brittle edit tool matches.
            if jid == "9fea161a-d61d-4a1a-aa64-1ba7edd3f3c7" and re.search(r"Edit: `in .*pipeline_health_snapshot.py", raw_last_error):
                if nonretry.get("remediated") is not True and nonretry_count >= ROSIE_EDIT_FAIL_LIMIT:
                    _,_,edit_code = run_openclaw([
                        "cron","edit",jid,"--message",ROSIE_MESSAGE_EDIT_GUARD
                    ])
                    if edit_code == 0:
                        append_report("  ✅ Remediated Rosie cron by switching to read-only self-improvement instructions (edit-mismatch guard).")
                        nonretry["remediated"] = True
                    else:
                        append_report("  ⚠️ Could not apply Rosie cron edit-mismatch guard. Manual intervention needed.")

            continue

        is_rl = is_rate_limited_error(raw_last_error)
        is_timeout = is_timeout_error(raw_last_error)

        entry = cooldowns.get(jid, {})
        if is_rl:
            retry_after = int(entry.get("retry_after", 0) or 0)
            if retry_after > now_sec:
                remaining = retry_after - now_sec
                skipped_rate_limit_cooldown += 1
                append_report(
                    f"- ⏳ Cooldown active for '{name}' ({jid}) after rate-limit; retry in {remaining}s"
                )
                continue

        if is_timeout:
            timeout_retry_after = int(entry.get("timeout_retry_after", 0) or 0)
            if timeout_retry_after > now_sec:
                remaining = timeout_retry_after - now_sec
                skipped_timeout_cooldown += 1
                append_report(
                    f"- ⏳ Cooldown active for '{name}' ({jid}) after timeout; retry in {remaining}s"
                )
                continue

        last_triggered_at = int(entry.get("last_triggered_at", 0) or 0)
        if last_triggered_at and (now_sec - last_triggered_at) < MIN_RETRY_INTERVAL_SEC:
            remaining = MIN_RETRY_INTERVAL_SEC - (now_sec - last_triggered_at)
            append_report(
                f"- ⏱️ Min retry interval active for '{name}' ({jid}); retry in {remaining}s"
            )
            continue

        if retry_attempts >= MAX_RETRIES_PER_RUN:
            append_report(
                f"- ⏸️ Reached CRON_MAX_RETRIES_PER_RUN={MAX_RETRIES_PER_RUN}; deferring remaining retryable jobs to next cycle"
            )
            break

        timeout_ms = select_retry_timeout_ms(raw_last_error, name)
        append_report(
            f"- 🔄 Retrying job '{name}' ({jid}) due to error: {raw_last_error} (timeout={timeout_ms}ms)"
        )
        retry_attempts += 1

        r_out, r_err, r_code = run_openclaw(["cron", "run", "--timeout", str(timeout_ms), str(jid)])

        combined_err = f"{(r_out or '').lower()} {(r_err or '').lower()}"
        retry_hit_rate_limit = is_rate_limited_error(combined_err)

        if r_code == 0 and not retry_hit_rate_limit:
            append_report("  ✅ Triggered successfully")
            retried_count += 1
            state_entry = cooldowns.get(jid, {})
            # Clear backoff on successful trigger.
            state_entry.pop("count", None)
            state_entry.pop("retry_after", None)
            state_entry.pop("timeout_count", None)
            state_entry.pop("timeout_retry_after", None)
            state_entry["job_name"] = name
            state_entry["last_triggered_at"] = now_sec
            state_entry["updated_at"] = now_sec
            cooldowns[jid] = state_entry
        else:
            retry_failures += 1
            if retry_hit_rate_limit or is_rl:
                prev = int((cooldowns.get(jid) or {}).get("count", 0) or 0) + 1
                delay = next_rate_limit_cooldown_sec(prev)
                state_entry = cooldowns.get(jid, {})
                state_entry.update({
                    "job_name": name,
                    "count": prev,
                    "retry_after": now_sec + delay,
                    "updated_at": now_sec,
                })
                cooldowns[jid] = state_entry
                append_report(
                    f"  ⚠️ Rate-limit detected; set cooldown {delay}s (count={prev}) before next retry"
                )
            elif is_timeout:
                prev = int((cooldowns.get(jid) or {}).get("timeout_count", 0) or 0) + 1
                delay = next_timeout_cooldown_sec(prev, name)
                state_entry = cooldowns.get(jid, {})
                state_entry.update({
                    "job_name": name,
                    "timeout_count": prev,
                    "timeout_retry_after": now_sec + delay,
                    "updated_at": now_sec,
                })
                cooldowns[jid] = state_entry
                append_report(
                    f"  ⚠️ Timeout detected; set cooldown {delay}s (timeout_count={prev}) before next retry"
                )
            else:
                append_report(f"  ❌ Retry trigger failed: {r_err or r_out}")

    save_cooldowns(cooldowns)

    if retry_attempts == 0:
        append_report("\n✅ No retryable failed jobs found.")
    else:
        append_report(
            f"\n📊 Retry summary: attempts={retry_attempts}, succeeded={retried_count}, failed={retry_failures}, cooldown_skips_rate_limit={skipped_rate_limit_cooldown}, cooldown_skips_timeout={skipped_timeout_cooldown}, max_retries_per_run={MAX_RETRIES_PER_RUN}"
        )

except Exception as e:
    append_report(f"❌ Critical script failure: {e}")
    sys.exit(1)
