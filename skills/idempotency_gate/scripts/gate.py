#!/usr/bin/env python3
"""Idempotency Gate helper.

Creates a small Action Contract record and prints a suggested idempotency key.
This is a lightweight guardrail: it doesn't execute anything; it documents intent.

Usage:
  gate.py --category external --action "send email" --target "lead:acme" \
    --payload-file path/to/payload.txt

"""

import argparse
import datetime as dt
import hashlib
import json
from pathlib import Path


def sha256_bytes(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def main() -> int:
    p = argparse.ArgumentParser()
    p.add_argument("--category", required=True, choices=["safe", "external", "irreversible", "prod"])
    p.add_argument("--action", required=True)
    p.add_argument("--target", required=True)
    p.add_argument("--payload", default="")
    p.add_argument("--payload-file")
    p.add_argument("--system", default="openclaw")
    p.add_argument("--outdir", default="self_improvement/idempotency")
    args = p.parse_args()

    payload = args.payload
    if args.payload_file:
        payload = Path(args.payload_file).read_text(encoding="utf-8")

    payload_hash = sha256_bytes(payload.encode("utf-8"))[:12]
    date_utc = dt.datetime.now(dt.timezone.utc).date().isoformat()
    action_slug = "-".join(args.action.lower().split())
    target_slug = "-".join(args.target.lower().split())

    key = f"{date_utc}:{args.system}:{action_slug}:{target_slug}:{payload_hash}"

    approval_required = "none"
    if args.category in {"external", "irreversible", "prod"}:
        approval_required = "user-confirm"

    contract = {
        "timestamp_utc": dt.datetime.now(dt.timezone.utc).isoformat(),
        "system": args.system,
        "category": args.category,
        "action": args.action,
        "target": args.target,
        "payload_hash": sha256_bytes(payload.encode("utf-8")),
        "idempotency_key": key,
        "approval_required": approval_required,
    }

    outdir = Path(args.outdir)
    outdir.mkdir(parents=True, exist_ok=True)
    outpath = outdir / f"{date_utc}_{action_slug}_{payload_hash}.json"
    outpath.write_text(json.dumps(contract, indent=2), encoding="utf-8")

    print("Action Contract")
    print("- Action:", args.action)
    print("- Scope/Target:", args.target)
    print("- Category:", args.category)
    print("- Idempotency key:", key)
    print("- Approval required?:", approval_required)
    print("- Saved:", str(outpath))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
