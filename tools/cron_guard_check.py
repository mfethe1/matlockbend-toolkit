#!/usr/bin/env python3
from __future__ import annotations

import json
import re
import subprocess
import sys
import time
from typing import Any


def _cron_interval_seconds(expr: str) -> int:
    parts = (expr or "").split()
    if len(parts) < 5:
        return 24 * 3600
    minute, hour = parts[0], parts[1]
    if minute.startswith("*/"):
        try:
            return max(60, int(minute[2:]) * 60)
        except ValueError:
            return 3600
    if minute.isdigit() and hour == "*":
        return 3600
    if minute.isdigit() and hour.isdigit():
        return 24 * 3600
    return 6 * 3600


def _load_jobs() -> list[dict[str, Any]]:
    proc = subprocess.run(["openclaw", "cron", "list", "--json"], capture_output=True, text=True, check=True)
    start = proc.stdout.find("{")
    if start == -1:
        raise RuntimeError("openclaw cron list --json did not return JSON")
    payload = json.loads(proc.stdout[start:])
    return payload.get("jobs", [])


def main() -> int:
    now_ms = int(time.time() * 1000)
    jobs = _load_jobs()
    issues: list[dict[str, Any]] = []

    for j in jobs:
        if not j.get("enabled", False):
            continue
        state = j.get("state") or {}
        name = j.get("name") or j.get("id")
        cons_err = int(state.get("consecutiveErrors") or 0)
        if cons_err > 0:
            issues.append({"job": name, "type": "consecutiveErrors", "value": cons_err})

        last_run = state.get("lastRunAtMs")
        next_run = state.get("nextRunAtMs")
        interval = _cron_interval_seconds(((j.get("schedule") or {}).get("expr") or ""))
        stale_limit_ms = max(2 * interval * 1000, 30 * 60 * 1000)
        # Avoid false positives for daily/weekly jobs that are simply waiting for their next window.
        if isinstance(next_run, int) and next_run > now_ms:
            continue
        if isinstance(last_run, int) and (now_ms - last_run) > stale_limit_ms:
            issues.append(
                {
                    "job": name,
                    "type": "stale",
                    "minutes_since_run": round((now_ms - last_run) / 60000, 1),
                    "stale_limit_minutes": round(stale_limit_ms / 60000, 1),
                }
            )

    out = {"ok": len(issues) == 0, "checked_jobs": len(jobs), "issues": issues}
    print(json.dumps(out, indent=2))
    return 0 if out["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
