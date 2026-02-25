#!/usr/bin/env python3
"""memU HTTP smoke test (contract-aware).

Checks:
1) /ready status from JiraFlow backend
2) Unauthenticated memU endpoints enforce auth (401/403)
3) Optional authenticated add/search-text/search roundtrip when MEMU_API_KEY is set

Exit 0 when required checks pass.
"""

from __future__ import annotations

import json
import os
import re
import subprocess
import time
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any, Dict, Tuple

DEFAULT_BASE = "https://api-production-86f5.up.railway.app"


def request_json(
    url: str,
    method: str = "GET",
    payload: Dict[str, Any] | None = None,
    headers: Dict[str, str] | None = None,
    timeout: int = 15,
) -> Tuple[int, Dict[str, Any] | str]:
    data = None
    req_headers = {"Content-Type": "application/json"}
    if headers:
        req_headers.update(headers)
    if payload is not None:
        data = json.dumps(payload).encode("utf-8")

    req = urllib.request.Request(url, data=data, headers=req_headers, method=method)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            body = resp.read().decode("utf-8", errors="replace")
            try:
                return resp.status, json.loads(body)
            except Exception:
                return resp.status, body
    except urllib.error.HTTPError as e:
        body = e.read().decode("utf-8", errors="replace")
        try:
            parsed: Dict[str, Any] | str = json.loads(body)
        except Exception:
            parsed = body
        return e.code, parsed
    except Exception as e:  # network/timeouts
        return 0, str(e)


def is_auth_enforced(status: int, body: Dict[str, Any] | str) -> bool:
    if status in (401, 403):
        return True
    if status == 500 and isinstance(body, dict):
        text = json.dumps(body).lower()
        return "invalid x-memu-key" in text or "invalid memu" in text
    return False


def is_rate_limited(status: int, body: Dict[str, Any] | str) -> bool:
    if status == 429:
        return True
    text = json.dumps(body).lower() if isinstance(body, dict) else str(body).lower()
    return "rate limit" in text


def extract_request_id(body: Dict[str, Any] | str) -> str:
    if not isinstance(body, dict):
        return ""
    if isinstance(body.get("request_id"), str):
        return body["request_id"]
    err = body.get("error")
    if isinstance(err, dict) and isinstance(err.get("request_id"), str):
        return err["request_id"]
    return ""


def _load_memu_key() -> str:
    env_key = os.getenv("MEMU_API_KEY", "").strip() or os.getenv("MEMU_SHARED_SECRET", "").strip()
    if env_key:
        return env_key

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
            return rail_key
    except Exception:
        pass

    secrets = Path(__file__).resolve().parents[1] / "SECRETS.md"
    if secrets.exists():
        text = secrets.read_text(errors="ignore")
        m = re.search(r"(?im)^\s*[-*]\s*\*\*memu[^\n:]*key[^\n:]*:\*\*\s*`([^`]+)`", text)
        if m:
            return m.group(1).strip()

    return ""


def _with_retry(url: str, payload: Dict[str, Any], headers: Dict[str, str], retries: int = 3) -> Tuple[int, Dict[str, Any] | str]:
    for attempt in range(1, retries + 1):
        code, body = request_json(url, method="POST", payload=payload, headers=headers)
        if not is_rate_limited(code, body):
            return code, body
        if attempt < retries:
            time.sleep(1.25 * attempt)
    return code, body


def _auth_post_with_fallback(url: str, payload: Dict[str, Any], api_key: str) -> Tuple[int, Dict[str, Any] | str, str]:
    """Try modern + legacy auth headers for compatibility across deployments."""
    header_candidates = [
        {"X-MemU-Key": api_key},
        {"X-API-Key": api_key},
        {"Authorization": f"Bearer {api_key}"},
    ]
    last_code, last_body = 0, ""
    for headers in header_candidates:
        code, body = _with_retry(url, payload=payload, headers=headers)
        header_name = next(iter(headers.keys()))
        if code == 200:
            return code, body, header_name
        last_code, last_body = code, body
    return last_code, last_body, "X-MemU-Key|X-API-Key|Authorization: Bearer"


def main() -> int:
    base = os.getenv("MEMU_BASE_URL", DEFAULT_BASE).rstrip("/")
    memu_base = f"{base}/api/v1/memu"
    api_key = _load_memu_key()

    print(f"[1/3] backend ready check: {base}/ready")
    ready_code, ready_body = request_json(f"{base}/ready")
    print(f"  -> http={ready_code} body={ready_body}")
    if ready_code != 200 or not isinstance(ready_body, dict) or ready_body.get("status") != "ready":
        print("FAIL: backend /ready not healthy")
        return 1

    checks = ready_body.get("checks") if isinstance(ready_body, dict) else {}
    if isinstance(checks, dict):
        critical = {"database", "redis"}
        bad_critical = [k for k in critical if str(checks.get(k, "")).lower() not in {"healthy", "ok", "ready"}]
        if bad_critical:
            print(f"FAIL: critical readiness checks not healthy: {', '.join(sorted(bad_critical))}")
            return 1
        noisy = [k for k, v in checks.items() if str(v).lower() in {"degraded", "unknown"}]
        if noisy:
            print(f"WARN: readiness degraded/unknown: {', '.join(sorted(noisy))}")

    print("[2/3] unauth contract checks")
    unauth_probes = [
        ("search", "/search", {"query": "healthcheck", "limit": 1}),
        ("search-text", "/search-text", {"query": "healthcheck", "limit": 1}),
        (
            "add",
            "/add",
            {
                "content": "memu_smoke_test_http unauth probe",
                "metadata": {"source": "tools/memu_smoke_test_http.py"},
            },
        ),
    ]
    unauth_failures = []
    unauth_rate_limited = []
    for name, path, payload in unauth_probes:
        code, body = _with_retry(f"{memu_base}{path}", payload=payload, headers={})
        print(f"  - {name}: http={code} body={body}")
        if is_auth_enforced(code, body):
            continue
        if is_rate_limited(code, body):
            unauth_rate_limited.append(name)
            continue
        unauth_failures.append(name)

    if unauth_failures:
        print(f"FAIL: unauth auth-enforcement failed for: {', '.join(unauth_failures)}")
        return 1
    if unauth_rate_limited:
        print(f"WARN: rate-limited unauth probes (inconclusive): {', '.join(unauth_rate_limited)}")

    print("[3/3] authenticated roundtrip (optional)")
    if not api_key:
        print("  -> SKIP (MEMU_API_KEY not set); required checks passed")
        print("SMOKE TEST: PASS ✅")
        return 0

    probe_id = f"memu-smoke-{int(time.time())}"

    add_code, add_body, add_header = _auth_post_with_fallback(
        f"{memu_base}/add",
        payload={
            "content": f"health probe {probe_id}",
            "metadata": {"probe_id": probe_id, "source": "tools/memu_smoke_test_http.py"},
        },
        api_key=api_key,
    )
    print(f"  - add ({add_header}): http={add_code} body={add_body}")
    if add_code != 200:
        rid = extract_request_id(add_body)
        print(f"FAIL: authenticated add failed (request_id={rid or 'n/a'})")
        return 1

    search_code, search_body, search_header = _auth_post_with_fallback(
        f"{memu_base}/search-text",
        payload={"query": probe_id, "limit": 3},
        api_key=api_key,
    )
    print(f"  - search-text ({search_header}): http={search_code} body={search_body}")
    if search_code != 200:
        rid = extract_request_id(search_body)
        print(f"FAIL: authenticated search-text failed (request_id={rid or 'n/a'})")
        return 1

    vector_code, vector_body, vector_header = _auth_post_with_fallback(
        f"{memu_base}/search",
        payload={"query": probe_id, "limit": 3},
        api_key=api_key,
    )
    print(f"  - search ({vector_header}): http={vector_code} body={vector_body}")
    if vector_code != 200:
        rid = extract_request_id(vector_body)
        print(f"FAIL: authenticated search failed (request_id={rid or 'n/a'})")
        return 1

    combined = json.dumps({"search_text": search_body, "search": vector_body})
    if probe_id not in combined:
        print("FAIL: probe_id not found in authenticated search results")
        return 1

    print("SMOKE TEST: PASS ✅")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
