#!/usr/bin/env python3
import json
import sys
import urllib.error
import urllib.request

PROBES = [
    ("local", "http://127.0.0.1:8000/search/recall"),
    ("production-api", "https://api-production-86f5.up.railway.app/api/v1/memu/search/recall"),
    ("production-root", "https://api-production-86f5.up.railway.app/search/recall"),
]
PAYLOAD = {"query": "health probe", "limit": 1}


def probe(label: str, url: str):
    req = urllib.request.Request(
        url,
        data=json.dumps(PAYLOAD).encode("utf-8"),
        headers={"Content-Type": "application/json"},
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


results = [probe(label, url) for label, url in PROBES]
any_ok = any(r["ok"] for r in results)
local_ok = any(r["label"] == "local" and r["ok"] for r in results)
prod_ok = any(r["label"].startswith("production") and r["ok"] for r in results)

for result in results:
    icon = "SUCCESS" if result["ok"] else "WARN"
    print(f"{icon}: {result['label']} recall probe -> status={result['status']} url={result['url']}")
    if result["body"]:
        print(f"  body={result['body']}")

if not any_ok:
    print("FAIL: no memU recall endpoint returned 200")
    sys.exit(1)

if local_ok and not prod_ok:
    print("WARN: recall works locally but production recall endpoint is unavailable")
elif prod_ok:
    print("SUCCESS: production recall endpoint responded")

sys.exit(0)
