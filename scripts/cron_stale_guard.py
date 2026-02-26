#!/usr/bin/env python3
import json, subprocess, time, re, sys


def parse_duration_ms(text: str) -> int:
    m = re.fullmatch(r"\s*(\d+)\s*([smhd])\s*", text or "")
    if not m:
        return 0
    n = int(m.group(1))
    unit = m.group(2)
    mult = {"s": 1000, "m": 60_000, "h": 3_600_000, "d": 86_400_000}[unit]
    return n * mult


raw = subprocess.check_output(["openclaw", "cron", "list", "--json"], text=True)
jobs = json.loads(raw).get("jobs", [])
now = int(time.time() * 1000)
issues = []

for j in jobs:
    if not j.get("enabled", False):
        continue
    st = j.get("state", {})
    ce = int(st.get("consecutiveErrors") or 0)
    if ce > 0:
        issues.append((j["id"], j["name"], f"consecutiveErrors={ce}"))

    sched = j.get("schedule", {})
    kind = sched.get("kind")
    last = st.get("lastRunAtMs")
    next_run = st.get("nextRunAtMs")

    if kind == "every" and last:
        interval = parse_duration_ms(sched.get("every", ""))
        if interval > 0 and (now - int(last)) > (2 * interval + 300_000):
            lag_min = int((now - int(last)) / 60000)
            issues.append((j["id"], j["name"], f"stale every-job lastRun={lag_min}m ago"))

    if kind == "cron" and next_run and now > int(next_run) + 600_000:
        late_min = int((now - int(next_run)) / 60000)
        issues.append((j["id"], j["name"], f"missed schedule nextRun late by {late_min}m"))

if not issues:
    print("OK: no stale/error cron jobs")
    sys.exit(0)

for iid, name, reason in issues:
    print(f"ISSUE {iid} | {name} | {reason}")

sys.exit(1)
