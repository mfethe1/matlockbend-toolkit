#!/usr/bin/env python3
import json
import os
import pathlib
import time
from urllib import request

BASE = "https://api-production-86f5.up.railway.app/api/v1/memu"
KEY_PATH = pathlib.Path.home() / ".openclaw" / "secrets" / "memu_api_key"


def post(endpoint: str, payload: dict, api_key: str):
    url = f"{BASE}/{endpoint}"
    body = json.dumps(payload).encode("utf-8")
    req = request.Request(url, data=body, method="POST")
    req.add_header("Content-Type", "application/json")
    req.add_header("X-API-Key", api_key)
    with request.urlopen(req, timeout=20) as resp:
        return resp.getcode(), json.loads(resp.read().decode("utf-8"))


def main():
    api_key = os.getenv("MEMU_API_KEY") or KEY_PATH.read_text().strip()
    ts = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
    checks = {
        "search": {"query": "rosie healthcheck", "top_k": 3},
        "search-text": {"query": "rosie healthcheck", "top_k": 3},
        "add": {
            "content": f"memu healthcheck {ts}",
            "metadata": {"source": "self_improvement", "agent": "rosie", "ts": ts},
        },
    }
    out = {"ok": True, "timestamp": ts, "results": {}}
    for ep, payload in checks.items():
        code, data = post(ep, payload, api_key)
        ok = code == 200 and ("error" not in data)
        out["results"][ep] = {
            "status": code,
            "ok": ok,
            "keys": sorted(list(data.keys()))[:8],
            "count": data.get("count"),
            "id": data.get("id"),
            "message": data.get("message"),
        }
        out["ok"] = out["ok"] and ok
    print(json.dumps(out, indent=2))


if __name__ == "__main__":
    main()
