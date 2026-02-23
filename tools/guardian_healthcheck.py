#!/usr/bin/env python3
from __future__ import annotations

import json
import os
import time
import urllib.error
import urllib.request
from pathlib import Path

BASE = "https://api-production-86f5.up.railway.app/api/v1/memu"


def req(path: str, method: str = "GET", body: dict | None = None, headers: dict | None = None):
    data = json.dumps(body).encode() if body is not None else None
    r = urllib.request.Request(f"{BASE}{path}", data=data, method=method)
    if body is not None:
        r.add_header("content-type", "application/json")
    for k, v in (headers or {}).items():
        r.add_header(k, v)
    try:
        with urllib.request.urlopen(r, timeout=20) as resp:
            return resp.status, resp.read().decode("utf-8")
    except urllib.error.HTTPError as e:
        return e.code, e.read().decode("utf-8")


def cron_health() -> dict:
    p = Path.home() / ".openclaw/cron/jobs.json"
    if not p.exists():
        return {"ok": False, "error": f"missing {p}"}
    data = json.loads(p.read_text())
    now = int(time.time() * 1000)
    broken = []
    stale = []
    for j in data.get("jobs", []):
        ce = int(j.get("consecutiveErrors", 0) or 0)
        if ce > 0:
            broken.append({"id": j.get("id"), "name": j.get("name"), "consecutiveErrors": ce})

        last_run = j.get("lastRunAtMs")
        next_run = j.get("nextRunAtMs")
        if not last_run or not next_run:
            continue
        interval = max(1, int(next_run) - int(last_run))
        overdue_ms = now - int(last_run)
        if overdue_ms > int(interval * 1.8):
            stale.append({
                "id": j.get("id"),
                "name": j.get("name"),
                "overdue_min": round(overdue_ms / 60000, 1),
                "expected_interval_min": round(interval / 60000, 1),
            })
    return {"ok": not broken and not stale, "broken": broken, "stale": stale, "total": len(data.get("jobs", []))}


def memu_contract() -> dict:
    key = os.getenv("MEMU_API_KEY", "") or os.getenv("MEMU_SHARED_SECRET", "")
    headers = {"X-MemU-Key": key} if key else {}

    health_code, health_body = req("/health")
    search_code, search_body = req("/search", method="POST", body={"query": "health", "k": 1}, headers=headers)
    search_text_code, search_text_body = req("/search-text", method="POST", body={"query": "health", "k": 1}, headers=headers)

    def wrapped_429(code: int, body: str) -> bool:
        b = (body or "").lower()
        return code == 500 and "httpexception" in b and "429" in b and "rate limit" in b

    add_code = None
    add_body = ""
    if os.getenv("MEMU_GUARDIAN_TEST_ADD", "0") in {"1", "true", "yes"}:
        add_code, add_body = req(
            "/add",
            method="POST",
            body={"content": "guardian health check", "metadata": {"agent": "lenny", "source": "guardian_healthcheck"}},
            headers=headers,
        )

    problems = []
    if health_code != 200:
        problems.append(f"health={health_code}")
    if wrapped_429(search_code, search_body):
        problems.append("search wraps 429 as 500")
    if wrapped_429(search_text_code, search_text_body):
        problems.append("search-text wraps 429 as 500")
    if add_code is not None and wrapped_429(add_code, add_body):
        problems.append("add wraps 429 as 500")

    return {
        "ok": len(problems) == 0,
        "problems": problems,
        "codes": {
            "health": health_code,
            "search": search_code,
            "search_text": search_text_code,
            "add": add_code,
        },
    }


def main() -> int:
    report = {"cron": cron_health(), "memu": memu_contract()}
    print(json.dumps(report, indent=2))
    return 0 if report["cron"]["ok"] and report["memu"]["ok"] else 2


if __name__ == "__main__":
    raise SystemExit(main())
