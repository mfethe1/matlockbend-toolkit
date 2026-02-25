#!/usr/bin/env python3
"""Fail-fast cron health validator.

Checks:
- enabled jobs with consecutiveErrors > 0
- enabled jobs whose nextRunAtMs is overdue beyond grace window

Usage:
  openclaw cron list --json | python3 tools/cron_health_guard.py
"""
from __future__ import annotations

import json
import sys
import time

GRACE_MS = 10 * 60 * 1000  # 10 minutes


def main() -> int:
    try:
        payload = json.load(sys.stdin)
    except Exception as exc:
        print(f"CRON_GUARD_ERROR: invalid json input ({exc})")
        return 2

    jobs = payload.get("jobs", []) if isinstance(payload, dict) else []
    now_ms = int(time.time() * 1000)

    failing = []
    stale = []

    for j in jobs:
        if not j.get("enabled", False):
            continue
        state = j.get("state") or {}
        c = int(state.get("consecutiveErrors") or 0)
        if c > 0:
            failing.append((j.get("id"), j.get("name"), c, state.get("lastStatus")))

        next_run = state.get("nextRunAtMs")
        running_at = state.get("runningAtMs")
        if isinstance(next_run, int) and next_run < now_ms - GRACE_MS and not running_at:
            stale.append((j.get("id"), j.get("name"), next_run, state.get("lastStatus")))

    if not failing and not stale:
        print("CRON_GUARD_OK")
        return 0

    for jid, name, c, status in failing:
        print(f"CRON_GUARD_FAIL consecutiveErrors={c} id={jid} name={name} lastStatus={status}")
    for jid, name, next_run, status in stale:
        age_min = max(0, (now_ms - next_run) // 60000)
        print(f"CRON_GUARD_FAIL stale_next_run overdue_min={age_min} id={jid} name={name} lastStatus={status}")

    return 1


if __name__ == "__main__":
    raise SystemExit(main())
