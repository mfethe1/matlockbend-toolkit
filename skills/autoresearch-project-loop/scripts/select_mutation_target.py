#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
from pathlib import Path


def main() -> int:
    p = argparse.ArgumentParser(description="Select weakest recent mutation target from scorecards")
    p.add_argument("--input", required=True, help="Path to scorecard JSON")
    p.add_argument("--window", type=int, default=20, help="Soft sample threshold for confidence notes")
    args = p.parse_args()

    payload = json.loads(Path(args.input).read_text(encoding="utf-8"))
    records = payload.get("records", [])
    if not records:
        raise SystemExit("no records found")

    ranked = sorted(records, key=lambda r: (float(r.get("primary_score", 0.0)), int(r.get("samples", 0))))
    target = ranked[0]
    result = {
        "agent_id": target.get("agent_id"),
        "layer": target.get("layer"),
        "primary_score": target.get("primary_score"),
        "samples": target.get("samples"),
        "weight": target.get("weight", 1.0),
        "confidence_note": "low_samples" if int(target.get("samples", 0)) < args.window else "ok",
        "reason": "lowest primary score in current window",
    }
    print(json.dumps(result, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
