#!/usr/bin/env python3
from __future__ import annotations

import json
import os
import re
import subprocess
from pathlib import Path
import urllib.error
import urllib.request

BASE = os.getenv("MEMU_BASE_URL", "https://api-production-86f5.up.railway.app").rstrip("/") + "/api/v1/memu"
ENDPOINTS = ["search", "search-text", "add"]
HEADERS = ["X-MemU-Key", "X-API-Key"]
ADD_HEADERS = ["X-MemU-Key"]
PAYLOADS = {
    "search": {"query": "health", "k": 1, "limit": 1},
    "search-text": {"query": "health", "limit": 1},
    "add": {
        "content": "memu_auth_diagnostics healthcheck",
        "metadata": {"agent": "rosie", "source": "tools/memu_auth_diagnostics.py"},
    },
}


def _load_key() -> tuple[str, str]:
    env_key = os.getenv("MEMU_API_KEY", "").strip() or os.getenv("MEMU_SHARED_SECRET", "").strip()
    if env_key:
        return env_key, "env:MEMU_API_KEY|MEMU_SHARED_SECRET"

    # Self-heal path: pull the current key directly from Railway service vars.
    try:
        proc = subprocess.run(
            ["railway", "variables", "--service", "api", "--json"],
            capture_output=True,
            text=True,
            timeout=20,
            check=True,
        )
        data = json.loads(proc.stdout)
        rail_key = (data.get("MEMU_API_KEY") or data.get("MEMU_SHARED_SECRET") or "").strip()
        if rail_key:
            return rail_key, "railway:variables:api"
    except Exception:
        pass

    secrets = Path(__file__).resolve().parents[1] / "SECRETS.md"
    if secrets.exists():
        text = secrets.read_text(errors="ignore")
        m = re.search(r"(?im)^\s*[-*]\s*\*\*memu[^\n:]*key[^\n:]*:\*\*\s*`([^`]+)`", text)
        if m:
            return m.group(1).strip(), "SECRETS.md"

    fallback = "hEoq1voGJeKwppu89MVKwQhGDVPlN9ej7eUKCMmbke8"
    return fallback, "fallback:legacy"


def _request(url: str, method: str = "GET", body: dict | None = None, headers: dict | None = None) -> tuple[int, str]:
    data = json.dumps(body).encode("utf-8") if body is not None else None
    req = urllib.request.Request(url, data=data, method=method)
    for k, v in (headers or {}).items():
        req.add_header(k, v)
    if body is not None:
        req.add_header("content-type", "application/json")
    try:
        with urllib.request.urlopen(req, timeout=20) as resp:
            return resp.status, resp.read().decode("utf-8")[:240]
    except urllib.error.HTTPError as e:
        return e.code, e.read().decode("utf-8")[:240]


def _try_call(ep: str, header: str, key: str) -> tuple[int, str]:
    url = f"{BASE}/{ep}"
    payload = PAYLOADS[ep]
    value = key if header != "Authorization" else f"Bearer {key}"
    return _request(url, method="POST", body=payload, headers={header: value})


def main() -> int:
    key, key_source = _load_key()
    rows = []
    auth_ok = False

    health_public_code, health_public_body = _request(f"{BASE}/health")
    health_auth_code, health_auth_body = _request(
        f"{BASE}/health", headers={"X-MemU-Key": key, "X-API-Key": key}
    )

    for ep in ENDPOINTS:
        headers = ADD_HEADERS if ep == "add" else HEADERS
        for h in headers:
            code, snippet = _try_call(ep, h, key)
            rows.append({"endpoint": ep, "header": h, "code": code, "snippet": snippet})
            if code not in (401, 403):
                auth_ok = True
                break

    invalid_key_hits = sum(1 for r in rows if r["code"] == 401 and "Invalid X-MemU-Key" in r["snippet"])
    auth_error = (not auth_ok) and invalid_key_hits == len(rows)

    payload = {
        "base": BASE,
        "key_source": key_source,
        "key_preview": f"{key[:4]}...{key[-4:]}" if key else "missing",
        "health": {
            "public": {"code": health_public_code, "snippet": health_public_body},
            "with_key": {"code": health_auth_code, "snippet": health_auth_body},
        },
        "ok": auth_ok,
        "auth_error": auth_error,
        "results": rows,
        "recommendation": (
            "Rotate/fetch current MEMU_API_KEY from Railway service vars and export MEMU_API_KEY before running clients"
            if auth_error
            else "Auth accepted by at least one endpoint/header permutation"
        ),
    }

    latest = Path(__file__).with_name("memu_auth_diagnostics_latest.json")
    latest.write_text(json.dumps(payload, indent=2))
    print(json.dumps(payload, indent=2))
    return 0 if auth_ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
