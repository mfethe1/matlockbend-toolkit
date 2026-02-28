#!/usr/bin/env python3
"""memU/JiraFlow health watchdog.

Checks critical memU endpoints and tracks consecutive failures.
Exits 0 when healthy, 1 when degraded.
"""

from __future__ import annotations

import argparse
import json
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path


def http_json(url: str, headers: dict, method: str = "GET", body: dict | None = None, timeout: int = 15):
    data = None
    if body is not None:
        data = json.dumps(body).encode("utf-8")
    req = urllib.request.Request(url=url, method=method, data=data)
    for k, v in headers.items():
        req.add_header(k, v)
    if body is not None:
        req.add_header("Content-Type", "application/json")
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        payload = resp.read().decode("utf-8", errors="replace")
        return resp.status, payload


def main() -> int:
    p = argparse.ArgumentParser()
    p.add_argument("--base-url", default="https://api-production-86f5.up.railway.app")
    p.add_argument("--api-key", required=True)
    p.add_argument("--state", default=str(Path.home() / ".openclaw/workspace/memory/.memu_watchdog_state.json"))
    args = p.parse_args()

    primary_headers = {"X-API-Key": args.api_key}
    fallback_headers = {"X-MemU-Key": args.api_key}

    checks = [
        ("root_health", "GET", f"{args.base_url}/health", None),
        ("memu_health", "GET", f"{args.base_url}/api/v1/memu/health", None),
        ("memu_search", "POST", f"{args.base_url}/api/v1/memu/search", {"query": "health-check", "limit": 1}),
        ("memu_add", "POST", f"{args.base_url}/api/v1/memu/add", {"content": f"watchdog ping {int(time.time())}", "memory_type": "fact", "agent_id": "watchdog", "confidence": 0.7}),
        (
            "memu_search_text",
            "POST",
            f"{args.base_url}/api/v1/memu/search-text",
            {"query": "health-check", "limit": 1},
        ),
    ]

    failures: list[str] = []
    results: dict[str, str] = {}

    for name, method, url, body in checks:
        try:
            try:
                status, payload = http_json(url, primary_headers, method=method, body=body)
            except urllib.error.HTTPError as e:
                if e.code != 401:
                    raise
                status, payload = http_json(url, fallback_headers, method=method, body=body)
            ok = 200 <= status < 300
            if not ok:
                failures.append(f"{name}: HTTP {status}")
            # detect known SQL typing regression
            if "IndeterminateDatatypeError" in payload:
                failures.append(f"{name}: IndeterminateDatatypeError")
            results[name] = f"{status}"
        except urllib.error.HTTPError as e:
            msg = e.read().decode("utf-8", errors="replace")
            failures.append(f"{name}: HTTPError {e.code} {msg[:180]}")
            results[name] = f"{e.code}"
        except Exception as e:
            failures.append(f"{name}: {type(e).__name__} {e}")
            results[name] = "ERR"

    state_path = Path(args.state)
    state_path.parent.mkdir(parents=True, exist_ok=True)
    prior = {"consecutive_failures": 0}
    if state_path.exists():
        try:
            prior = json.loads(state_path.read_text())
        except Exception:
            prior = {"consecutive_failures": 0}

    consecutive = 0 if not failures else int(prior.get("consecutive_failures", 0)) + 1
    state = {
        "last_run": int(time.time()),
        "results": results,
        "consecutive_failures": consecutive,
        "failures": failures,
    }
    state_path.write_text(json.dumps(state, indent=2))

    if failures:
        print(json.dumps({"ok": False, "consecutive_failures": consecutive, "failures": failures}, indent=2))
        return 1

    print(json.dumps({"ok": True, "results": results}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
