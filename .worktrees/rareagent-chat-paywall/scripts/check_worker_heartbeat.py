#!/usr/bin/env python3
"""Check JiraFlow worker heartbeat keys in Redis.

Useful when Railway/production dashboards show "worker heartbeat missing".

Reads REDIS_URL via JiraFlow settings (same as API/worker) and prints:
- which heartbeat keys exist
- remaining TTL
- decoded JSON payload (timestamp/host/pid/queue)

Usage:
  python scripts/check_worker_heartbeat.py
  python scripts/check_worker_heartbeat.py --raw
"""

from __future__ import annotations

import argparse
import json
from typing import Any


def _parse_args() -> argparse.Namespace:
    p = argparse.ArgumentParser()
    p.add_argument(
        "--raw",
        action="store_true",
        help="Print raw payload bytes instead of parsed JSON.",
    )
    return p.parse_args()


def _safe_json_loads(data: bytes) -> Any:
    try:
        return json.loads(data.decode("utf-8"))
    except Exception:
        return None


def main() -> int:
    args = _parse_args()

    # Import here so the script works from repo root without installation.
    from jiraflow.core.cache import cache
    from jiraflow.worker.settings import WorkerSettings

    try:
        _ = cache.client
    except RuntimeError:
        cache.init()

    client = cache.client

    keys = WorkerSettings.health_check_keys()

    print("JiraFlow Worker Heartbeat")
    print(f"Keys: {keys}")

    found_any = False

    for key in keys:
        payload = client.get(key)
        ttl = client.ttl(key)

        if payload is None:
            print(f"- {key}: MISSING")
            continue

        found_any = True
        print(f"- {key}: PRESENT (ttl={ttl}s)")

        if args.raw:
            print(f"  raw: {payload!r}")
            continue

        parsed = _safe_json_loads(payload)
        if parsed is None:
            print("  payload: <unparseable>")
        else:
            print(f"  payload: {json.dumps(parsed, indent=2, sort_keys=True)}")

    if not found_any:
        print("\nNo heartbeat keys found. Likely causes:")
        print("- worker process not running")
        print("- worker can't reach Redis (URL/creds/network)")
        print("- wrong Redis instance/env wiring")
        return 2

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
