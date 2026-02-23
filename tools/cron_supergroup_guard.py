#!/usr/bin/env python3
"""Auto-detect/fix Telegram cron delivery targets that need supergroup chat IDs.

Rule: if gateway logs show "group chat was upgraded to a supergroup chat",
normalize cron delivery targets that look like old group IDs (-123...).
"""
from __future__ import annotations

import argparse
import json
import re
import subprocess
from pathlib import Path

LOG_PATH = Path.home() / ".openclaw" / "logs" / "gateway.err.log"
UPGRADE_ERR = "group chat was upgraded to a supergroup chat"


def run(cmd: list[str]) -> subprocess.CompletedProcess:
    return subprocess.run(cmd, capture_output=True, text=True, check=False)


def load_jobs() -> list[dict]:
    res = run(["openclaw", "cron", "list", "--json"])
    if res.returncode != 0:
        raise RuntimeError(res.stderr.strip() or res.stdout.strip())
    out = res.stdout.strip()
    start = out.find("{")
    end = out.rfind("}")
    if start < 0 or end < 0 or end <= start:
        raise RuntimeError(f"Unable to parse cron list JSON output: {out[:400]}")
    payload = json.loads(out[start : end + 1])
    return payload.get("jobs", [])


def needs_upgrade_fix(chat_id: str) -> bool:
    # Telegram supergroups typically use -100xxxxxxxxxx format.
    return chat_id.startswith("-") and not chat_id.startswith("-100") and chat_id[1:].isdigit()


def to_supergroup_id(chat_id: str) -> str:
    return f"-100{chat_id[1:]}"


def recent_upgrade_error_seen(lines: int) -> bool:
    if not LOG_PATH.exists():
        return False
    data = LOG_PATH.read_text(errors="ignore").splitlines()[-lines:]
    return any(UPGRADE_ERR in line for line in data)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--apply", action="store_true", help="apply fixes via openclaw cron edit")
    ap.add_argument("--log-lines", type=int, default=400, help="gateway.err lines to scan")
    args = ap.parse_args()

    if not recent_upgrade_error_seen(args.log_lines):
        print("NO_UPGRADE_ERRORS")
        return 0

    jobs = load_jobs()
    candidates: list[tuple[str, str, str]] = []
    for j in jobs:
        delivery = j.get("delivery") or {}
        if delivery.get("channel") != "telegram":
            continue
        chat_id = str(delivery.get("to", "")).strip()
        if not chat_id or not needs_upgrade_fix(chat_id):
            continue
        candidates.append((j.get("id", ""), j.get("name", ""), to_supergroup_id(chat_id)))

    if not candidates:
        print("NO_CANDIDATES")
        return 0

    for job_id, name, new_to in candidates:
        if args.apply:
            res = run(["openclaw", "cron", "edit", job_id, "--to", new_to])
            status = "OK" if res.returncode == 0 else "FAIL"
            print(f"{status} {job_id} -> {new_to} ({name})")
        else:
            print(f"DRYRUN {job_id} -> {new_to} ({name})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
