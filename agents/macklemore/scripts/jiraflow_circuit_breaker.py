#!/usr/bin/env python3
"""
JiraFlow Error Rate Circuit Breaker
Owner: Macklemore
Purpose: Monitor JiraFlow 500s/rate-limits via synthetic log.
         If error rate >5% in last 15 min, send P0 alert to Telegram.
         Outputs: OK | OPEN:<rate>% <details>
"""

import json
import sys
import subprocess
from datetime import datetime, timezone, timedelta
from pathlib import Path

JSONL_FILE = Path("/Users/mfethe/openclaw-shared/workspace/logs/jiraflow-synthetic.jsonl")
WINDOW_MINUTES = 15
THRESHOLD_PCT = 5.0
TELEGRAM_GROUP = "-1003259411852"  # Self Improvement group


def load_recent_runs(window_minutes: int) -> list[dict]:
    if not JSONL_FILE.exists():
        return []
    cutoff = datetime.now(timezone.utc) - timedelta(minutes=window_minutes)
    runs = []
    for line in JSONL_FILE.read_text().splitlines():
        line = line.strip()
        if not line:
            continue
        try:
            entry = json.loads(line)
            ts = datetime.fromisoformat(entry["timestamp"].replace("Z", "+00:00"))
            if ts >= cutoff:
                runs.append(entry)
        except Exception:
            continue
    return runs


def check_circuit() -> tuple[str, str]:
    """Returns (status, detail). status: OK | OPEN"""
    runs = load_recent_runs(WINDOW_MINUTES)
    if not runs:
        return "OK", "no data in window"

    total = sum(r.get("total", 0) for r in runs)
    failed = sum(r.get("fail", 0) for r in runs)
    if total == 0:
        return "OK", "no checks in window"

    rate = (failed / total) * 100.0
    detail = f"{failed}/{total} checks failed ({rate:.1f}%) over last {WINDOW_MINUTES}m"

    if rate > THRESHOLD_PCT:
        return "OPEN", detail
    return "OK", detail


def send_alert(detail: str) -> None:
    msg = f"🚨 JiraFlow Circuit Breaker OPEN\n{detail}\nAction: pause active testing, investigate Railway logs.\nTime: {datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')}"
    try:
        subprocess.run(
            ["openclaw", "message", "send", "--channel", "telegram",
             "--target", TELEGRAM_GROUP, "--message", msg],
            timeout=15, capture_output=True
        )
    except Exception as e:
        print(f"Alert send failed: {e}", file=sys.stderr)


def main():
    status, detail = check_circuit()
    timestamp = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    if status == "OPEN":
        print(f"[{timestamp}] CIRCUIT OPEN: {detail}")
        send_alert(detail)
        sys.exit(1)
    else:
        print(f"[{timestamp}] CIRCUIT OK: {detail}")
        sys.exit(0)


if __name__ == "__main__":
    main()
