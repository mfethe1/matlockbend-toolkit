#!/usr/bin/env python3
"""Lightweight cron health guard.

Checks:
- consecutiveErrors > 0
- stale runs (enabled jobs with lastRunAt too old vs observed interval)
"""

from __future__ import annotations

import json
import subprocess
import sys
import time
from typing import Any, Dict, List


def get_jobs() -> List[Dict[str, Any]]:
    out = subprocess.check_output(["openclaw", "cron", "list", "--json"], text=True)
    payload = json.loads(out)
    return payload.get("jobs", [])


def expected_interval_ms(job: Dict[str, Any]) -> int | None:
    state = job.get("state", {})
    sched = job.get("schedule", {})
    if sched.get("kind") == "every":
        return int(sched.get("everyMs", 0)) or None

    last_run = state.get("lastRunAtMs")
    next_run = state.get("nextRunAtMs")
    if isinstance(last_run, int) and isinstance(next_run, int):
        delta = next_run - last_run
        if delta > 0:
            return delta
    return None


def analyze(jobs: List[Dict[str, Any]]) -> Dict[str, Any]:
    now_ms = int(time.time() * 1000)
    issues: List[Dict[str, Any]] = []

    for job in jobs:
        if not job.get("enabled", False):
            continue
        state = job.get("state", {})
        name = job.get("name", job.get("id"))
        job_id = job.get("id")

        if int(state.get("consecutiveErrors", 0) or 0) > 0:
            issues.append({"id": job_id, "name": name, "type": "consecutive_errors", "value": state.get("consecutiveErrors")})

        last_run = state.get("lastRunAtMs")
        if not isinstance(last_run, int):
            continue

        interval = expected_interval_ms(job)
        if not interval:
            continue

        grace = max(interval * 3, 15 * 60 * 1000)
        age = now_ms - last_run
        running = state.get("runningAtMs") is not None
        next_run = state.get("nextRunAtMs")
        # Prefer schedule slippage over raw age to avoid false positives after anchor resets.
        late_by = None
        if isinstance(next_run, int):
            late_by = now_ms - next_run

        is_late = late_by is not None and late_by > max(interval, 10 * 60 * 1000)
        if is_late and age > grace and not running:
            issues.append(
                {
                    "id": job_id,
                    "name": name,
                    "type": "stale_run",
                    "ageMinutes": round(age / 60000, 1),
                    "lateByMinutes": round((late_by or 0) / 60000, 1),
                    "graceMinutes": round(grace / 60000, 1),
                }
            )

    return {
        "ok": len(issues) == 0,
        "total_jobs": len(jobs),
        "issues": issues,
    }


def main() -> int:
    try:
        jobs = get_jobs()
        report = analyze(jobs)
        print(json.dumps(report, indent=2))
        return 0 if report["ok"] else 1
    except Exception as e:
        print(json.dumps({"ok": False, "error": str(e)}))
        return 2


if __name__ == "__main__":
    sys.exit(main())
