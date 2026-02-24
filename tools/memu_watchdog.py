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
from typing import Any

import requests

BASE = os.getenv("MEMU_BASE_URL", "https://api-production-86f5.up.railway.app/api/v1/memu")
TIMEOUT = float(os.getenv("MEMU_WATCHDOG_TIMEOUT", "12"))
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

    secrets = Path("/Users/mfethe/openclaw-shared/workspace/SECRETS.md")
    if secrets.exists():
        text = secrets.read_text(encoding="utf-8", errors="ignore")
        m = re.search(r"\b(memu_[A-Za-z0-9_\-]+)\b", text)
        if m:
            return m.group(1)
    return None


def _post(path: str, payload: dict[str, Any], headers: dict[str, str]) -> CheckResult:
    url = BASE + path
    try:
        r = requests.post(url, json=payload, headers=headers, timeout=TIMEOUT)
        ok = 200 <= r.status_code < 300
        detail = r.text[:240].replace("\n", " ")
        return CheckResult(path, r.status_code, ok, detail)
    except Exception as e:  # noqa: BLE001
        return CheckResult(path, None, False, str(e))


def _get(path: str, headers: dict[str, str]) -> CheckResult:
    url = BASE + path
    try:
        r = requests.get(url, headers=headers, timeout=TIMEOUT)
        ok = 200 <= r.status_code < 300
        detail = r.text[:240].replace("\n", " ")
        return CheckResult(path, r.status_code, ok, detail)
    except Exception as e:  # noqa: BLE001
        return CheckResult(path, None, False, str(e))


def main() -> int:
    key = _find_key()
    headers = {"X-MemU-Key": key} if key else {}
    probe = f"watchdog-probe-{int(time.time())}"

    checks = [
        _get("/health", headers),
        _post("/search", {"query": "watchdog", "limit": 1}, headers),
        _post("/add", {"content": probe, "metadata": {"source": "watchdog"}}, headers),
        _post("/search-text", {"query": probe, "limit": 1}, headers),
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
