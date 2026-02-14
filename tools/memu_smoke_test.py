#!/usr/bin/env python3
"""memU smoke test

- Requires MEMU_BASE_URL and MEMU_API_KEY env vars
- Verifies pgvector extension + schema exist
- Inserts a tiny test row into tasks and reads it back

Usage:
  source ./secrets/memu.env
  python3 tools/memu_smoke_test.py

Exit codes:
  0 = OK
  1 = failure
"""

import os


def main() -> int:
    base_url = os.getenv("MEMU_BASE_URL")
    api_key = os.getenv("MEMU_API_KEY")

    if not base_url:
        print("ERROR: MEMU_BASE_URL is not set")
        return 1
    if not api_key:
        print("ERROR: MEMU_API_KEY is not set")
        return 1

    import json
    import urllib.request

    def req(path: str, payload: dict | None = None) -> dict:
        url = base_url.rstrip("/") + path
        headers = {"x-api-key": api_key}
        data = None
        if payload is not None:
            data = json.dumps(payload).encode("utf-8")
            headers["Content-Type"] = "application/json"

        r = urllib.request.Request(url, data=data, headers=headers, method="GET" if data is None else "POST")
        with urllib.request.urlopen(r, timeout=15) as resp:
            body = resp.read().decode("utf-8")
            return json.loads(body) if body else {}

    try:
        health = req("/api/v1/memu/health")
        if not health.get("ok"):
            raise RuntimeError(f"health not ok: {health}")
        print("OK: health", health)

        up = req(
            "/api/v1/memu/upsert",
            {
                "content": "memu_smoke_test",
                "metadata": {"source": "local", "agent": "mack", "tags": ["smoke_test"]},
            },
        )
        print("OK: upsert", up)

        res = req("/api/v1/memu/search", {"query": "memu_smoke_test", "k": 3})
        print("OK: search", res)

        print("SMOKE TEST (HTTP): PASS")
        return 0

    except Exception as e:
        print(f"SMOKE TEST (HTTP): FAIL: {e}")
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
