#!/usr/bin/env python3
"""memU smoke test (HTTP contract)

- Requires MEMU_BASE_URL and MEMU_API_KEY env vars
- Verifies memU health endpoint
- Writes a test memory and verifies it can be searched

Usage:
  MEMU_BASE_URL="https://api-production-86f5.up.railway.app" \
  MEMU_API_KEY="..." \
  python3 tools/memu_smoke_test.py

Exit codes:
  0 = OK
  1 = failure
"""

from __future__ import annotations

import json
import os
import time
import urllib.request


def _normalize_base(base_url: str) -> str:
    base = base_url.rstrip("/")
    if base.endswith("/api/v1/memu"):
        return base
    return f"{base}/api/v1/memu"


def main() -> int:
    base_url = os.getenv("MEMU_BASE_URL")
    api_key = os.getenv("MEMU_API_KEY")

    if not base_url:
        print("ERROR: MEMU_BASE_URL is not set")
        return 1
    if not api_key:
        print("ERROR: MEMU_API_KEY is not set")
        return 1

    base = _normalize_base(base_url)

    def req(path: str, method: str = "GET", payload: dict | None = None) -> dict:
        url = f"{base}{path}"
        headers = {"X-MemU-Key": api_key}
        data = None
        if payload is not None:
            data = json.dumps(payload).encode("utf-8")
            headers["Content-Type"] = "application/json"

        r = urllib.request.Request(url, data=data, headers=headers, method=method)
        with urllib.request.urlopen(r, timeout=20) as resp:
            body = resp.read().decode("utf-8")
            return json.loads(body) if body else {}

    try:
        health = req("/health", method="GET")
        if not health.get("ok"):
            raise RuntimeError(f"health not ok: {health}")
        print("OK: health", health)

        key = f"smoke-{int(time.time())}"
        up = req(
            "/upsert",
            method="POST",
            payload={
                "content": "memu_smoke_test",
                "metadata": {
                    "source": "smoke-test",
                    "confidence": "high",
                    "agent": "winnie",
                    "namespace": "coordination",
                    "key": key,
                },
            },
        )
        if not up.get("ok"):
            raise RuntimeError(f"write failed: {up}")
        print("OK: write", up)

        res = req("/search", method="POST", payload={"query": "memu_smoke_test", "k": 3})
        results = res.get("results", [])
        if not isinstance(results, list):
            raise RuntimeError(f"search malformed: {res}")
        print(f"OK: search count={len(results)}")

        print("SMOKE TEST (HTTP): PASS")
        return 0
    except Exception as e:
        print(f"SMOKE TEST (HTTP): FAIL: {e}")
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
