#!/usr/bin/env python3
import json
import re
import subprocess
import sys
import time
from datetime import datetime, timezone


def run_cron_list_json() -> dict:
    proc = subprocess.run(["cron", "list", "--json"], capture_output=True, text=True)
    raw = (proc.stdout or "") + (proc.stderr or "")
    m = re.search(r"\{\s*\"jobs\"\s*:", raw)
    if not m:
        raise RuntimeError("Could not parse `cron list --json` output")
    payload = json.loads(raw[m.start():])
    return payload


def fmt_age(ms: int | None, now_ms: int) -> str:
    if not ms:
        return "never"
    sec = max(0, (now_ms - ms) // 1000)
    h, rem = divmod(sec, 3600)
    m, _ = divmod(rem, 60)
    return f"{h}h{m:02d}m"


def main() -> int:
    data = run_cron_list_json()
    jobs = data.get("jobs", [])
    now_ms = int(time.time() * 1000)

    findings = []
    checks = {
        "enabled": 0,
        "erroring": 0,
        "stale_hourly": 0,
        "overdue": 0,
        "silent_delivery": 0,
    }

    for j in jobs:
        if not j.get("enabled"):
            continue
        checks["enabled"] += 1
        st = j.get("state", {})
        name = j.get("name", j.get("id", "unknown"))

        cons = int(st.get("consecutiveErrors") or 0)
        if cons > 0:
            checks["erroring"] += 1
            findings.append(f"ERROR {name}: consecutiveErrors={cons}")

        last_ms = st.get("lastRunAtMs")
        next_ms = st.get("nextRunAtMs")
        lower_name = name.lower()
        hourly_guard = ("hourly self-improvement" in lower_name) and ("market hours" not in lower_name)
        # Avoid stale false-positives for jobs already scheduled to run soon.
        # If the next run is within 90 minutes, treat as healthy cadence even if
        # the most recent successful run was older (e.g., after scheduler restarts).
        next_soon = bool(next_ms and (int(next_ms) - now_ms) <= 90 * 60 * 1000)
        if hourly_guard and last_ms and (now_ms - int(last_ms) > 2 * 3600 * 1000) and not st.get("runningAtMs") and not next_soon:
            checks["stale_hourly"] += 1
            findings.append(f"STALE {name}: lastRun={fmt_age(int(last_ms), now_ms)} ago")

        running_ms = st.get("runningAtMs")
        if next_ms and (now_ms - int(next_ms) > 10 * 60 * 1000) and not running_ms:
            checks["overdue"] += 1
            findings.append(f"OVERDUE {name}: nextRun missed by {fmt_age(int(next_ms), now_ms)}")

        delivery = j.get("delivery", {})
        payload_msg = (j.get("payload", {}) or {}).get("message", "")
        expected_no_reply = (
            ("NO_REPLY" in payload_msg)
            or ("stay silent" in payload_msg.lower())
            or ("heartbeat-state-guard" in lower_name)
            or lower_name.startswith("logging:")
        )
        if (
            delivery.get("mode") == "announce"
            and st.get("lastRunStatus") == "ok"
            and st.get("lastDelivered") is False
            and not expected_no_reply
        ):
            checks["silent_delivery"] += 1
            findings.append(f"DELIVERY {name}: ran ok but not delivered (status={st.get('lastDeliveryStatus')})")

    print(json.dumps({
        "ts": datetime.now(timezone.utc).isoformat(),
        "checks": checks,
        "findings": findings,
        "ok": len(findings) == 0,
    }, indent=2))

    return 0 if len(findings) == 0 else 2


if __name__ == "__main__":
    sys.exit(main())
