import json
import os
import sys
from pathlib import Path

import requests

BASE_URL = "https://api-production-86f5.up.railway.app"


def load_memu_key() -> str:
    key = os.getenv("MEMU_API_KEY", "").strip()
    if key:
        return key
    secret_file = Path.home() / ".openclaw" / "secrets" / "memu_api_key"
    if secret_file.exists():
        return secret_file.read_text(encoding="utf-8").strip()
    return ""


def check_endpoint(endpoint: str, payload: dict, headers: dict) -> tuple[int, dict | str]:
    url = f"{BASE_URL}{endpoint}"
    resp = requests.post(url, headers=headers, json=payload, timeout=12)
    try:
        body = resp.json()
    except Exception:
        body = resp.text[:300]
    return resp.status_code, body


def main() -> int:
    memu_key = load_memu_key()
    if not memu_key:
        print("MEMU_WATCHDOG_FAIL: missing memU key (MEMU_API_KEY or ~/.openclaw/secrets/memu_api_key)")
        return 1

    headers = {"Content-Type": "application/json", "X-API-Key": memu_key}

    checks = [
        ("/api/v1/memu/search", {"query": "health check", "limit": 1}),
        ("/api/v1/memu/search-text", {"query": "health check", "limit": 1}),
        (
            "/api/v1/memu/add",
            {"content": "memu watchdog canary", "metadata": {"source": "memu_watchdog"}},
        ),
    ]

    failed = []
    results = []
    for endpoint, payload in checks:
        code, body = check_endpoint(endpoint, payload, headers)
        ok = code == 200 and (not isinstance(body, dict) or body.get("ok", True))
        results.append({"endpoint": endpoint, "code": code, "ok": ok})
        if not ok:
            failed.append({"endpoint": endpoint, "code": code, "body": body})

    if failed:
        print("MEMU_WATCHDOG_FAIL:")
        print(json.dumps({"results": results, "failed": failed}, indent=2)[:2000])
        return 1

    print("MEMU_WATCHDOG_OK:")
    print(json.dumps({"results": results}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
