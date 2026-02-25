#!/usr/bin/env python3
"""Cron guard: fail fast on unhealthy OpenClaw cron state.

Checks:
- consecutiveErrors > 0
- stale last run for recurring jobs (default 3x expected interval, capped at 24h)
"""

from __future__ import annotations

import json
import subprocess
import sys
import time
from typing import Any

MAX_STALE_MS = 24 * 60 * 60 * 1000


def _run_json(cmd: list[str]) -> dict[str, Any]:
    out = subprocess.check_output(cmd, text=True)
    return json.loads(out)


def _expected_ms(schedule: dict[str, Any]) -> int | None:
    kind = schedule.get("kind")
    if kind == "every":
        return int(schedule.get("everyMs") or 0) or None
    if kind == "cron":
        expr = str(schedule.get("expr") or "")
        # Support simple forms we commonly use: */N in minute/hour field.
        parts = expr.split()
        if len(parts) >= 5:
            minute, hour = parts[0], parts[1]
            if minute.startswith("*/") and minute[2:].isdigit():
                return int(minute[2:]) * 60 * 1000
            if hour.startswith("*/") and hour[2:].isdigit() and minute.isdigit():
                return int(hour[2:]) * 60 * 60 * 1000
            if minute.isdigit() and hour == "*":
                return 60 * 60 * 1000
            if minute.isdigit() and hour.isdigit():
                return 24 * 60 * 60 * 1000
    return None


def main() -> int:
    data = _run_json(["openclaw", "cron", "list", "--json"])
    jobs = data.get("jobs", [])
    now = int(time.time() * 1000)

    unhealthy: list[str] = []
    for j in jobs:
        name = j.get("name", j.get("id", "unknown"))
        state = j.get("state") or {}
        errors = int(state.get("consecutiveErrors") or 0)
        if errors > 0:
            unhealthy.append(f"{name}: consecutiveErrors={errors}")
            continue

        last = state.get("lastRunAtMs")
        expected = _expected_ms(j.get("schedule") or {})
        next_run = state.get("nextRunAtMs")
        if last and expected:
            stale_threshold = min(expected * 3, MAX_STALE_MS)
            age = now - int(last)
            # If scheduler still has a valid upcoming run, don't flag as stale.
            if next_run and now <= int(next_run) + (5 * 60 * 1000):
                continue
            if age > stale_threshold:
                unhealthy.append(f"{name}: stale ageMs={age} thresholdMs={stale_threshold}")

    if unhealthy:
        print("CRON_GUARD_FAIL")
        for item in unhealthy:
            print(f"- {item}")
        return 2

    print(f"CRON_GUARD_OK jobs={len(jobs)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
