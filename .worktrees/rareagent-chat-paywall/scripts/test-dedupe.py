#!/usr/bin/env python3
"""
memU Dedupe Endpoint — Integration Test Script

Tests the DELETE /api/v1/memu/dedupe endpoint.
Runs dry_run=true by default (safe, no data deleted).

Usage:
  python scripts/test-dedupe.py
  MEMU_BASE_URL=http://localhost:8000 python scripts/test-dedupe.py
  DRY_RUN=false python scripts/test-dedupe.py  # DANGER: actually deletes

Env vars:
  MEMU_BASE_URL    - defaults to production Railway URL
  MEMU_API_KEY     - loaded from ~/.openclaw/secrets/memu_api_key if not set
  DRY_RUN          - "false" to execute real deletes (default: true)
"""

from __future__ import annotations

import json
import os
import sys
import urllib.error
import urllib.request
from pathlib import Path

BASE_URL = os.environ.get("MEMU_BASE_URL", "https://api-production-86f5.up.railway.app").rstrip("/")
DRY_RUN = os.environ.get("DRY_RUN", "true").lower() != "false"


def get_api_key() -> str:
    key = os.environ.get("MEMU_API_KEY", "")
    if not key:
        secret_path = Path.home() / ".openclaw" / "secrets" / "memu_api_key"
        if secret_path.exists():
            key = secret_path.read_text().strip()
    if not key:
        print("ERROR: MEMU_API_KEY not set and ~/.openclaw/secrets/memu_api_key not found", file=sys.stderr)
        sys.exit(1)
    return key


def request_json(url: str, method: str = "GET", payload: dict | None = None, api_key: str = "") -> tuple[int, dict]:
    data = json.dumps(payload).encode() if payload else None
    req = urllib.request.Request(
        url,
        data=data,
        method=method,
        headers={
            "Content-Type": "application/json",
            "X-Api-Key": api_key,
            "X-MemU-Key": api_key,
        },
    )
    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            body = resp.read().decode()
            return resp.status, json.loads(body) if body else {}
    except urllib.error.HTTPError as e:
        body = e.read().decode()
        try:
            return e.code, json.loads(body)
        except Exception:
            return e.code, {"error": body}


def print_result(label: str, status: int, body: dict) -> None:
    ok = "✅" if 200 <= status < 300 else "❌"
    print(f"\n{ok} {label} [{status}]")
    print(json.dumps(body, indent=2))


def main() -> int:
    api_key = get_api_key()
    failures = 0

    print(f"memU Dedupe Test")
    print(f"  Base URL : {BASE_URL}")
    print(f"  Dry Run  : {DRY_RUN}")
    print(f"  API Key  : {'*' * 8}{api_key[-4:]}")

    # ── 1. Health check ───────────────────────────────────────────────────────
    status_code, body = request_json(f"{BASE_URL}/api/v1/memu/health", api_key=api_key)
    print_result("Health check", status_code, body)
    if status_code != 200:
        print("FATAL: Health check failed — skipping dedupe test")
        return 1

    # ── 2. Dedupe dry_run (exact_content strategy) ────────────────────────────
    payload = {
        "strategy": "exact_content",
        "dry_run": DRY_RUN,
        "similarity_threshold": 0.95,
    }
    status_code, body = request_json(
        f"{BASE_URL}/api/v1/memu/dedupe",
        method="DELETE",
        payload=payload,
        api_key=api_key,
    )
    print_result(f"Dedupe (strategy=exact_content, dry_run={DRY_RUN})", status_code, body)
    if status_code != 200:
        print(f"  FAIL: Expected 200, got {status_code}")
        failures += 1
    else:
        assert "found" in body, "Response missing 'found' field"
        assert "deleted" in body, "Response missing 'deleted' field"
        assert "dry_run" in body, "Response missing 'dry_run' field"
        assert body["dry_run"] == DRY_RUN, f"dry_run mismatch: {body['dry_run']} != {DRY_RUN}"
        if DRY_RUN:
            assert body["deleted"] == 0, f"dry_run=true but deleted={body['deleted']}"
        print(f"\n  Summary: found={body['found']} duplicates, deleted={body['deleted']}")
        if body.get("note"):
            print(f"  Note: {body['note']}")

    # ── 3. Safety check: threshold below floor ────────────────────────────────
    status_code, body = request_json(
        f"{BASE_URL}/api/v1/memu/dedupe",
        method="DELETE",
        payload={"strategy": "exact_content", "similarity_threshold": 0.70, "dry_run": True},
        api_key=api_key,
    )
    print_result("Safety gate (threshold=0.70 → expect 400)", status_code, body)
    if status_code != 400:
        print(f"  FAIL: Expected 400, got {status_code}")
        failures += 1

    # ── 4. Semantic strategy (expect graceful note, not error) ────────────────
    status_code, body = request_json(
        f"{BASE_URL}/api/v1/memu/dedupe",
        method="DELETE",
        payload={"strategy": "semantic_similarity", "dry_run": True},
        api_key=api_key,
    )
    print_result("Semantic strategy (dry_run=True)", status_code, body)
    if status_code != 200:
        print(f"  FAIL: Expected 200, got {status_code}")
        failures += 1
    elif body.get("note"):
        print(f"  Note: {body['note']}")

    # ── 5. Auth check (bad key) ───────────────────────────────────────────────
    status_code, body = request_json(
        f"{BASE_URL}/api/v1/memu/dedupe",
        method="DELETE",
        payload={"strategy": "exact_content", "dry_run": True},
        api_key="bad-key-should-fail",
    )
    print_result("Auth gate (bad key → expect 401)", status_code, body)
    if status_code != 401:
        print(f"  FAIL: Expected 401, got {status_code}")
        failures += 1

    # ── Result ────────────────────────────────────────────────────────────────
    print(f"\n{'=' * 50}")
    if failures == 0:
        print("✅ All tests passed")
    else:
        print(f"❌ {failures} test(s) failed")
    return failures


if __name__ == "__main__":
    sys.exit(main())
