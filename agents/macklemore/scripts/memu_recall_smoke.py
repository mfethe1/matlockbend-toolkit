#!/usr/bin/env python3
import json
import os
import sys
import urllib.error
import urllib.request
from pathlib import Path

PAYLOAD = {"query": "health probe", "q": "health probe", "limit": 1}


def load_key() -> str:
    key = (os.getenv("MEMU_API_KEY") or os.getenv("MEMU_SHARED_SECRET") or "").strip()
    if key:
        return key
    secret_path = Path.home() / ".openclaw" / "secrets" / "memu_api_key"
    if secret_path.exists():
        return secret_path.read_text().strip()
    return ""


KEY = load_key()
PROBES = [
    ("local-search", "http://127.0.0.1:8000/search", bool(KEY)),
    ("local-search-text", "http://127.0.0.1:8000/search-text?query=health+probe", bool(KEY)),
    ("production-search", "https://api-production-86f5.up.railway.app/api/v1/memu/search", bool(KEY)),
    ("production-search-text", "https://api-production-86f5.up.railway.app/api/v1/memu/search-text", bool(KEY)),
]


def probe(label: str, url: str, use_auth: bool):
    headers = {"Content-Type": "application/json"}
    if use_auth and KEY:
        if "127.0.0.1" in url or "localhost" in url:
            headers["X-API-Key"] = "memu-dev-key"
        else:
            headers["X-MemU-Key"] = KEY
            headers["X-API-Key"] = KEY
    req = urllib.request.Request(
        url,
        data=json.dumps(PAYLOAD).encode("utf-8"),
        headers=headers,
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=10) as resp:
            body = resp.read().decode("utf-8", errors="replace")
            return {"label": label, "url": url, "ok": resp.status == 200, "status": resp.status, "body": body[:240]}
    except urllib.error.HTTPError as exc:
        body = exc.read().decode("utf-8", errors="replace")
        return {"label": label, "url": url, "ok": False, "status": exc.code, "body": body[:240]}
    except Exception as exc:
        return {"label": label, "url": url, "ok": False, "status": "ERR", "body": str(exc)}


results = [probe(label, url, use_auth) for label, url, use_auth in PROBES]
any_ok = any(r["ok"] for r in results)
local_ok = any(r["label"].startswith("local") and r["ok"] for r in results)
prod_ok = any(r["label"].startswith("production") and r["ok"] for r in results)

for result in results:
    icon = "SUCCESS" if result["ok"] else "WARN"
    print(f"{icon}: {result['label']} retrieval probe -> status={result['status']} url={result['url']}")
    if result["body"]:
        print(f"  body={result['body']}")

if not any_ok:
    print("FAIL: no memU retrieval endpoint returned 200")
    sys.exit(1)

if local_ok and not prod_ok:
    print("WARN: retrieval works locally but production retrieval endpoint is unavailable")
elif prod_ok:
    print("SUCCESS: production retrieval endpoint responded")

sys.exit(0)
