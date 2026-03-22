"""Worker heartbeat check helper.

This is a lightweight script meant for cron/CI/Railway jobs.

It calls the public JiraFlow endpoint:
  GET /health/worker

Exit codes:
  0 = healthy
  2 = degraded/unhealthy (monitoring should alert)
  3 = request/parse error

Usage:
  python scripts/check_worker_health.py --base-url https://api.example.com
  python scripts/check_worker_health.py --base-url https://api.example.com --max-age-seconds 120

Env:
  JIRAFLOW_BASE_URL: default base URL if --base-url omitted
  JIRAFLOW_TIMEOUT_SECONDS: request timeout (default 5)

Tip:
  Pair this with an external monitor (UptimeRobot / cron + webhook) to detect
  stuck background workers even when the API itself is healthy.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from typing import Any

import httpx


def _env_float(name: str, default: float) -> float:
    raw = os.getenv(name)
    if raw is None or raw.strip() == "":
        return default
    try:
        return float(raw)
    except ValueError:
        return default


def main() -> int:
    parser = argparse.ArgumentParser(description="Check JiraFlow worker heartbeat (/health/worker)")
    parser.add_argument(
        "--base-url",
        default=os.getenv("JIRAFLOW_BASE_URL", "http://localhost:8000"),
        help="Base URL for the JiraFlow API (default: env JIRAFLOW_BASE_URL or http://localhost:8000)",
    )
    parser.add_argument(
        "--timeout",
        type=float,
        default=_env_float("JIRAFLOW_TIMEOUT_SECONDS", 5.0),
        help="HTTP timeout in seconds (default: env JIRAFLOW_TIMEOUT_SECONDS or 5)",
    )
    parser.add_argument(
        "--pretty",
        action="store_true",
        help="Pretty-print the JSON response",
    )
    parser.add_argument(
        "--header",
        action="append",
        default=[],
        help=(
            "Extra request header in the form 'Name: Value'. Can be repeated. "
            "Useful when /health/worker is behind an auth proxy."
        ),
    )
    parser.add_argument(
        "--bearer-token",
        default=os.getenv("JIRAFLOW_BEARER_TOKEN"),
        help=(
            "Bearer token to send as Authorization header. "
            "Default: env JIRAFLOW_BEARER_TOKEN"
        ),
    )
    parser.add_argument(
        "--max-age-seconds",
        type=float,
        default=None,
        help=(
            "Optional max allowed worker heartbeat age (seconds). "
            "If set, the script exits 2 when details.age_seconds exceeds this threshold. "
            "Useful for external monitors that want an explicit staleness gate."
        ),
    )

    args = parser.parse_args()
    url = args.base_url.rstrip("/") + "/health/worker"

    headers: dict[str, str] = {}
    if args.bearer_token:
        headers["Authorization"] = f"Bearer {args.bearer_token}"

    for raw in args.header or []:
        if ":" not in raw:
            print(f"ERROR: invalid --header value (expected 'Name: Value'): {raw}")
            return 3
        name, value = raw.split(":", 1)
        name = name.strip()
        value = value.strip()
        if not name:
            print(f"ERROR: invalid --header name: {raw}")
            return 3
        headers[name] = value

    try:
        with httpx.Client(timeout=args.timeout, headers=headers) as client:
            resp = client.get(url)
    except Exception as e:
        print(f"ERROR: request failed: {e}")
        return 3

    try:
        data: dict[str, Any] = resp.json()
    except Exception as e:
        print(f"ERROR: invalid JSON response ({resp.status_code}): {e}")
        print(resp.text[:1000])
        return 3

    if args.pretty:
        print(json.dumps(data, indent=2, sort_keys=True))
    else:
        print(json.dumps(data, separators=(",", ":"), sort_keys=True))

    # Treat any non-2xx as a failing signal.
    if resp.status_code < 200 or resp.status_code >= 300:
        return 2

    status = (data.get("status") or "").lower()
    if status != "healthy":
        return 2

    if args.max_age_seconds is not None:
        try:
            details = data.get("details") or {}
            age = details.get("age_seconds")
            if age is None:
                # Be conservative: if we asked for an age gate but the API didn't
                # return one, treat as degraded so monitors still alert.
                print("ERROR: max-age-seconds set but response missing details.age_seconds")
                return 2
            if float(age) > float(args.max_age_seconds):
                print(
                    f"ERROR: worker heartbeat too old: age_seconds={age} > max_age_seconds={args.max_age_seconds}"
                )
                return 2
        except Exception as e:
            print(f"ERROR: unable to evaluate max-age-seconds gate: {e}")
            return 3

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
