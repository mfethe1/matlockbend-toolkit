#!/usr/bin/env python3
"""memU watchdog: verify core memU endpoints and raise actionable failure signals.

Exit codes:
- 0: all checks passed
- 2: one or more required checks failed
"""

from __future__ import annotations

import json
import os
import re
import sys
import time
from dataclasses import dataclass, asdict
from pathlib import Path
from typing import Any, Callable

import requests

BASE = os.getenv("MEMU_BASE_URL", "https://api-production-86f5.up.railway.app/api/v1/memu")
TIMEOUT = float(os.getenv("MEMU_WATCHDOG_TIMEOUT", "12"))
RETRIES = int(os.getenv("MEMU_WATCHDOG_RETRIES", "3"))
OUT_PATH = Path(os.getenv("MEMU_WATCHDOG_OUT", "tools/memu_watchdog_latest.json"))


@dataclass
class CheckResult:
    name: str
    status: int | None
    ok: bool
    detail: str


def _find_key() -> str | None:
    for var in ("MEMU_SHARED_SECRET", "MEMU_API_KEY"):
        v = os.getenv(var)
        if v:
            return v

    # Check standard secret file location
    secret_file = Path(os.path.expanduser("~/.openclaw/secrets/memu_api_key"))
    if secret_file.exists():
        return secret_file.read_text(encoding="utf-8").strip()

    secrets = Path("/Users/mfethe/openclaw-shared/workspace/SECRETS.md")
    if not secrets.exists():
        return None

    text = secrets.read_text(encoding="utf-8", errors="ignore")

    # Prefer explicit memU API key declaration if present.
    explicit = re.findall(r"memU API Key:\s*`(memu_[A-Za-z0-9_\-]+)`", text, flags=re.IGNORECASE)
    if explicit:
        return explicit[-1]

    # Fallback: last token-looking memu key in file (newest entries are usually appended).
    all_keys = re.findall(r"\b(memu_[A-Za-z0-9_\-]+)\b", text)
    if all_keys:
        return all_keys[-1]

    return None


def _request_with_retry(method: str, url: str, **kwargs: Any) -> requests.Response:
    last_exc: Exception | None = None
    for attempt in range(1, RETRIES + 1):
        try:
            r = requests.request(method, url, timeout=TIMEOUT, **kwargs)
            if r.status_code not in (429, 500, 502, 503, 504):
                return r
            if attempt == RETRIES:
                return r
            time.sleep(min(0.5 * (2 ** (attempt - 1)), 3.0))
        except Exception as e:  # noqa: BLE001
            last_exc = e
            if attempt == RETRIES:
                raise
            time.sleep(min(0.5 * (2 ** (attempt - 1)), 3.0))
    if last_exc:
        raise last_exc
    raise RuntimeError("unreachable")


def _auth_header_variants(key: str | None) -> list[dict[str, str]]:
    if not key:
        return [{}]
    return [
        {"X-MemU-Key": key},
        {"X-API-Key": key},
        {"Authorization": f"Bearer {key}"},
    ]


def _post(
    path: str,
    payload: dict[str, Any],
    auth_headers: list[dict[str, str]],
    validator: Callable[[requests.Response], tuple[bool, str]] | None = None,
) -> CheckResult:
    url = BASE + path
    last: CheckResult | None = None
    for headers in auth_headers:
        try:
            r = _request_with_retry("POST", url, json=payload, headers=headers)
            ok = 200 <= r.status_code < 300
            detail = r.text[:240].replace("\n", " ")
            if r.status_code in (401, 403):
                last = CheckResult(path, r.status_code, False, f"auth_failed via {list(headers.keys()) or ['none']}: body={detail}")
                continue
            if ok and validator:
                ok, vdetail = validator(r)
                if not ok:
                    detail = f"validation_failed: {vdetail}; body={detail}"
            return CheckResult(path, r.status_code, ok, detail)
        except Exception as e:  # noqa: BLE001
            last = CheckResult(path, None, False, str(e))
    return last or CheckResult(path, None, False, "request_failed")


def _get(path: str, auth_headers: list[dict[str, str]]) -> CheckResult:
    url = BASE + path
    last: CheckResult | None = None
    for headers in auth_headers:
        try:
            r = _request_with_retry("GET", url, headers=headers)
            ok = 200 <= r.status_code < 300
            detail = r.text[:240].replace("\n", " ")
            if r.status_code in (401, 403):
                last = CheckResult(path, r.status_code, False, f"auth_failed via {list(headers.keys()) or ['none']}: body={detail}")
                continue
            return CheckResult(path, r.status_code, ok, detail)
        except Exception as e:  # noqa: BLE001
            last = CheckResult(path, None, False, str(e))
    return last or CheckResult(path, None, False, "request_failed")


def main() -> int:
    key = _find_key()
    auth_headers = _auth_header_variants(key)
    probe = f"watchdog-probe-{int(time.time())}"

    def _validate_add(resp: requests.Response) -> tuple[bool, str]:
        try:
            data = resp.json()
        except Exception as e:  # noqa: BLE001
            return False, f"invalid_json: {e}"
        if not data.get("ok"):
            return False, "missing ok=true"
        if not data.get("id"):
            return False, "missing id"
        return True, "ok"

    def _validate_search_contains_probe(resp: requests.Response) -> tuple[bool, str]:
        try:
            data = resp.json()
        except Exception as e:  # noqa: BLE001
            return False, f"invalid_json: {e}"
        results = data.get("results") or []
        found = any((r.get("content") == probe) for r in results if isinstance(r, dict))
        if not found:
            return False, f"probe_not_found_in_results count={len(results)}"
        return True, "ok"

    checks = [
        _get("/health", auth_headers),
        _post("/search", {"query": "watchdog", "limit": 1}, auth_headers),
        _post(
            "/add",
            {
                "content": probe,
                "metadata": {
                    "source": "watchdog",
                    "namespace": "system",
                    "agent": "winnie",
                    "key": probe,
                },
            },
            auth_headers,
            validator=_validate_add,
        ),
        _post(
            "/search-text",
            {"query": probe, "limit": 1},
            auth_headers,
            validator=_validate_search_contains_probe,
        ),
    ]

    failures = [c for c in checks if not c.ok]
    payload = {
        "ts": int(time.time()),
        "base": BASE,
        "ok": len(failures) == 0,
        "checks": [asdict(c) for c in checks],
        "failures": [asdict(c) for c in failures],
    }
    OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    OUT_PATH.write_text(json.dumps(payload, indent=2), encoding="utf-8")

    if failures:
        print("MEMU_WATCHDOG_FAIL")
        for f in failures:
            print(f"- {f.name}: status={f.status} detail={f.detail}")
        return 2

    print("MEMU_WATCHDOG_OK")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
