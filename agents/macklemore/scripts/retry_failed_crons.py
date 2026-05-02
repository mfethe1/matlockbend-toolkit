#!/usr/bin/env python3
import json
import re
import subprocess
import sys
import time
from typing import Any

TRANSIENT_ERROR_PATTERNS = (
    "cron: job interrupted by gateway restart",
)

NETWORK_PATTERNS = (
    r"Network request.*failed",
    r"Connection error",
    r"ECONNREFUSED",
    r"ETIMEDOUT",
    r"ENOTFOUND",
    r"sendMessage.*failed",
    r"Message failed",
    r"fetch failed",
    r"socket hang up",
)

RETRYABLE_ERROR_REASONS = {"timeout"}
RECENT_RETRY_WINDOW_MS = 5 * 60 * 1000


def is_transient_restart_interruption(state: dict[str, Any]) -> bool:
    last_error = (state.get("lastError") or "").strip().lower()
    return any(pattern in last_error for pattern in TRANSIENT_ERROR_PATTERNS)


def is_retryable_network_error(state: dict[str, Any]) -> bool:
    last_error = state.get("lastError", "") or ""
    if any(re.search(pattern, last_error, re.IGNORECASE) for pattern in NETWORK_PATTERNS):
        return True
    last_error_reason = (state.get("lastErrorReason") or "").strip().lower()
    return last_error_reason in RETRYABLE_ERROR_REASONS


def should_retry_job(job: dict[str, Any], now_ms: int) -> tuple[bool, str]:
    if not job.get("enabled", True):
        return False, "disabled"

    state = job.get("state") or {}
    if (state.get("lastStatus") or "").lower() != "error":
        return False, "not-error"

    if is_transient_restart_interruption(state):
        return False, "gateway-restart"

    if not is_retryable_network_error(state):
        return False, "not-retryable"

    running_at_ms = state.get("runningAtMs")
    if isinstance(running_at_ms, (int, float)) and running_at_ms > 0:
        return False, "already-running"

    last_run_at_ms = state.get("lastRunAtMs")
    if isinstance(last_run_at_ms, (int, float)) and now_ms - int(last_run_at_ms) < RECENT_RETRY_WINDOW_MS:
        return False, "cooldown"

    return True, "retry"


def load_jobs() -> list[dict[str, Any]]:
    result = subprocess.run(["openclaw", "cron", "list", "--json"], capture_output=True, text=True)
    if result.returncode != 0:
        raise RuntimeError(f"Failed to list crons: {result.stderr.strip() or result.stdout.strip()}")
    data = json.loads(result.stdout)
    return data.get("jobs", [])


def retry_job(job_id: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(["openclaw", "cron", "run", job_id], capture_output=True, text=True)


def main() -> int:
    try:
        jobs = load_jobs()
        now_ms = int(time.time() * 1000)
        recovered = []
        skipped: dict[str, int] = {}

        for job in jobs:
            should_retry, reason = should_retry_job(job, now_ms)
            if not should_retry:
                skipped[reason] = skipped.get(reason, 0) + 1
                continue

            job_id = job.get("id")
            name = job.get("name", job_id)
            result = retry_job(job_id)
            if result.returncode == 0:
                recovered.append(name)
                print(f"Retrying failed cron: {name}")
            else:
                print(f"Retry failed for {name}: {result.stderr.strip() or result.stdout.strip()}")

        summary = {"recovered": recovered, "skipped": skipped}
        print(json.dumps(summary, indent=2))
        return 0
    except Exception as exc:
        print(f"Error checking crons: {exc}")
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
