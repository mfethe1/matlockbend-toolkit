#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
import os
import re
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Any


@dataclass
class CheckResult:
    name: str
    ok: bool
    reason: str


def _load_manifest(path: Path) -> dict[str, Any]:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError as exc:
        raise RuntimeError(f"Manifest not found: {path}") from exc
    except json.JSONDecodeError as exc:
        raise RuntimeError(f"Invalid JSON manifest: {path} ({exc})") from exc


def _parse_nonempty(value: str | None) -> bool:
    return bool(value and value.strip())


def _check_required(name: str) -> CheckResult:
    value = os.getenv(name)
    if _parse_nonempty(value):
        return CheckResult(name=name, ok=True, reason="present")
    return CheckResult(name=name, ok=False, reason="missing")


def _check_equals(name: str, expected: str) -> CheckResult:
    value = os.getenv(name)
    if value == expected:
        return CheckResult(name=name, ok=True, reason=f"equals:{expected}")
    if value is None:
        return CheckResult(name=name, ok=False, reason=f"missing (expected {expected})")
    return CheckResult(name=name, ok=False, reason=f"value '{value}' != expected '{expected}'")


def _check_any_of(group: list[str], label: str) -> CheckResult:
    present = [name for name in group if _parse_nonempty(os.getenv(name))]
    if present:
        return CheckResult(name=label, ok=True, reason=f"present:{','.join(present)}")
    return CheckResult(name=label, ok=False, reason=f"missing any of {group}")


def _check_regex(name: str, pattern: str) -> CheckResult:
    value = os.getenv(name)
    if value is None:
        return CheckResult(name=name, ok=False, reason="missing")
    if re.search(pattern, value):
        return CheckResult(name=name, ok=True, reason=f"regex:{pattern}")
    return CheckResult(name=name, ok=False, reason=f"value does not match /{pattern}/")


def evaluate(job_name: str, cfg: dict[str, Any]) -> tuple[bool, list[CheckResult]]:
    checks: list[CheckResult] = []

    for name in cfg.get("required", []):
        checks.append(_check_required(name))

    for item in cfg.get("required_equals", []):
        checks.append(_check_equals(item["name"], str(item["value"])))

    for item in cfg.get("required_any_of", []):
        names = item.get("names", [])
        label = item.get("label") or "any_of"
        checks.append(_check_any_of(names, label))

    for item in cfg.get("required_regex", []):
        checks.append(_check_regex(item["name"], item["pattern"]))

    ok = all(c.ok for c in checks)
    return ok, checks


def main() -> int:
    ap = argparse.ArgumentParser(description="Cron preflight env validator")
    ap.add_argument("--manifest", default="scripts/cron_env_manifest.json", help="Path to JSON manifest")
    ap.add_argument("--job", required=True, help="Job name key in manifest")
    ap.add_argument("--json", action="store_true", help="Emit JSON output")
    args = ap.parse_args()

    manifest = _load_manifest(Path(args.manifest))
    jobs = manifest.get("jobs", {})
    if args.job not in jobs:
        raise RuntimeError(f"Job '{args.job}' not found in manifest {args.manifest}")

    cfg = jobs[args.job]
    ok, checks = evaluate(args.job, cfg)

    payload = {
        "job": args.job,
        "ok": ok,
        "checks": [{"name": c.name, "ok": c.ok, "reason": c.reason} for c in checks],
    }

    if args.json:
        print(json.dumps(payload))
    else:
        print(f"preflight job={args.job} ok={str(ok).lower()} checks={len(checks)}")
        for c in checks:
            status = "ok" if c.ok else "fail"
            print(f"- {status} {c.name}: {c.reason}")

    return 0 if ok else 2


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except Exception as exc:  # noqa: BLE001
        print(f"preflight error: {exc}", file=sys.stderr)
        raise SystemExit(3)
