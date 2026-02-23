#!/usr/bin/env python3
"""Fail fast when injected bootstrap files exceed context-safe limits."""
from __future__ import annotations
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
LIMITS = {
    "MEMORY.md": 20000,
    "TOOLS.md": 4768,
    "IDENTITY.md": 372,
}

failed = []
for name, limit in LIMITS.items():
    p = ROOT / name
    if not p.exists():
        continue
    size = p.stat().st_size
    status = "OK" if size <= limit else "FAIL"
    print(f"{name}: {size} bytes (limit {limit}) => {status}")
    if size > limit:
        failed.append((name, size, limit))

if failed:
    print("\nBootstrap size check failed:")
    for name, size, limit in failed:
        print(f"- {name}: {size} > {limit}")
    sys.exit(1)

print("All bootstrap files within configured limits.")
