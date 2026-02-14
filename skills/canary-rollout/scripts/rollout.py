#!/usr/bin/env python3
"""Canary Rollout Helper.

Determines if a feature/experiment should be enabled for a given target.
Uses deterministic hashing for stable rollouts based on percentage.

Usage:
  rollout.py --feature new_search_logic --target user:mike --default-pct 10
  Exit code 0: ENABLED (stdout "ENABLED")
  Exit code 1: DISABLED (stdout "DISABLED")

"""

import argparse
import hashlib
import json
import sys
from pathlib import Path


def get_pct(feature: str, target: str) -> int:
    """Deterministic 0-100 from feature+target."""
    s = f"{feature}:{target}"
    h = hashlib.sha256(s.encode("utf-8")).hexdigest()
    # Use first 8 chars -> int -> mod 100
    return int(h[:8], 16) % 100


def main() -> int:
    p = argparse.ArgumentParser()
    p.add_argument("--feature", required=True)
    p.add_argument("--target", required=True)
    p.add_argument("--default-pct", type=int, default=0)
    p.add_argument("--config", default="self_improvement/rollout_config.json")
    args = p.parse_args()

    enabled = False
    pct = args.default_pct
    whitelist = []
    blacklist = []

    # Load config if exists
    config_path = Path(args.config)
    if config_path.exists():
        try:
            data = json.loads(config_path.read_text(encoding="utf-8"))
            if args.feature in data:
                f = data[args.feature]
                if isinstance(f, dict):
                    pct = f.get("pct", pct)
                    whitelist = f.get("whitelist", [])
                    blacklist = f.get("blacklist", [])
                    if not f.get("enabled", True):
                        print("DISABLED (Config override)")
                        return 1
        except Exception as e:
            print(f"WARN: Config error: {e}", file=sys.stderr)

    # Specific overrides
    if args.target in whitelist:
        print("ENABLED (Whitelist)")
        return 0
    if args.target in blacklist:
        print("DISABLED (Blacklist)")
        return 1

    # Percentage rollout
    rollout_val = get_pct(args.feature, args.target)
    if rollout_val < pct:
        print(f"ENABLED ({rollout_val} < {pct})")
        return 0
    else:
        print(f"DISABLED ({rollout_val} >= {pct})")
        return 1


if __name__ == "__main__":
    sys.exit(main())
