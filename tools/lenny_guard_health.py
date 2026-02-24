#!/usr/bin/env python3
from __future__ import annotations

import json
import os
import subprocess
import sys
import time
import urllib.request
import urllib.error
from pathlib import Path

WORKDIR = Path(__file__).resolve().parents[1]
MEMU_BASE = "https://api-production-86f5.up.railway.app/api/v1/memu"
READY_URL = "https://api-production-86f5.up.railway.app/ready"
STALE_FACTOR = 2.2  # stale when now-lastRun > 2.2x expected interval


def sh(cmd: list[str]) -> str:
    return subprocess.check_output(cmd, cwd=WORKDIR, text=True)


def load_memu_key() -> str:
    env_key = (os.getenv("MEMU_API_KEY") or "").strip()
    if env_key:
        return env_key
    try:
        data = json.loads(sh(["railway", "variables", "--service", "api", "--json"]))
        return (data.get("MEMU_API_KEY") or data.get("MEMU_SHARED_SECRET") or "").strip()
    except Exception:
        return ""


def http_post(url: str, body: dict, headers: dict | None = None) -> tuple[int, str]:
    data = json.dumps(body).encode("utf-8")
    req = urllib.request.Request(url, data=data, method="POST", headers={"content-type": "application/json", **(headers or {})})
    try:
        with urllib.request.urlopen(req, timeout=20) as resp:
            return resp.status, resp.read().decode("utf-8")[:180]
    except urllib.error.HTTPError as e:
        return e.code, e.read().decode("utf-8")[:180]


def http_get(url: str) -> tuple[int, str]:
    req = urllib.request.Request(url, method="GET")
    with urllib.request.urlopen(req, timeout=20) as resp:
        return resp.status, resp.read().decode("utf-8")[:180]


def schedule_interval_seconds(schedule: dict) -> int | None:
    expr = (schedule or {}).get("expr", "")
    if expr.startswith("*/") and expr.split()[1:] == ["*", "*", "*", "*"]:
        try:
            return int(expr.split()[0][2:]) * 60
        except ValueError:
            return None
    return None


def parse_ready_nonhealthy(body: str) -> list[dict]:
    findings: list[dict] = []
    try:
        payload = json.loads(body)
        checks = payload.get("checks", {}) if isinstance(payload, dict) else {}
        for name, status in checks.items():
            if status != "healthy":
                findings.append({"service": name, "status": status})
    except Exception:
        findings.append({"service": "ready_payload", "status": "unparseable"})
    return findings


def main() -> int:
    now_ms = int(time.time() * 1000)

    cron_raw = sh(["cron", "list", "--json"])
    start = cron_raw.find("{")
    jobs = json.loads(cron_raw[start:])["jobs"]
    unhealthy = []
    stale = []
    for j in jobs:
        st = j.get("state", {})
        if st.get("consecutiveErrors", 0) > 0:
            unhealthy.append({"name": j.get("name"), "errors": st.get("consecutiveErrors")})
        last = st.get("lastRunAtMs")
        iv = schedule_interval_seconds(j.get("schedule", {}))
        if last and iv and now_ms - last > int(iv * 1000 * STALE_FACTOR):
            stale.append({"name": j.get("name"), "lagMin": round((now_ms - last) / 60000, 1)})

    ready_code, ready_body = http_get(READY_URL)
    ready_nonhealthy = parse_ready_nonhealthy(ready_body)
    memu_key = load_memu_key()
    memu_headers = {"X-MemU-Key": memu_key} if memu_key else {}
    memu_checks = {
        "search": http_post(f"{MEMU_BASE}/search", {"query": "health", "limit": 1}, memu_headers),
        "search-text": http_post(f"{MEMU_BASE}/search-text", {"query": "health", "limit": 1}, memu_headers),
        "add": http_post(
            f"{MEMU_BASE}/add",
            {
                "content": f"lenny_guard_health {int(time.time())}",
                "metadata": {"agent": "lenny", "source": "tools/lenny_guard_health.py"},
            },
            memu_headers,
        ),
    }

    log = Path.home() / ".openclaw/logs/gateway.err.log"
    tail = sh(["tail", "-n", "120", str(log)])
    new_gate_errs = [
        line for line in tail.splitlines() if "Proxy headers detected from untrusted address" in line or "insufficient_quota" in line
    ]

    report = {
        "cron": {"jobs": len(jobs), "unhealthy": unhealthy, "stale": stale},
        "ready": {"code": ready_code, "body": ready_body, "nonhealthy_checks": ready_nonhealthy},
        "memu": {k: {"code": v[0], "snippet": v[1]} for k, v in memu_checks.items()},
        "gateway_warn_matches": len(new_gate_errs),
    }
    print(json.dumps(report, indent=2))

    ok = (
        not unhealthy
        and not stale
        and ready_code == 200
        and all(v[0] == 200 for v in memu_checks.values())
    )
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
