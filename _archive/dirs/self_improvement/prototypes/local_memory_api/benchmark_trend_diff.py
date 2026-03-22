#!/usr/bin/env python3
"""Compare latest two benchmark snapshots and flag regressions."""

from __future__ import annotations

import json
from pathlib import Path

METRICS = [
    "lexical_recall",
    "semantic_recall",
    "hybrid_recall",
    "lexical_mrr",
    "semantic_mrr",
    "hybrid_mrr",
]

DELTA_EPS = 1e-6
PROVIDER_PAIR_DELTA_TOLERANCE = {
    ("local", "local"): 1e-6,
    ("openai", "openai"): 1e-6,
    ("voyage", "voyage"): 1e-6,
    ("local", "openai"): 0.08,
    ("openai", "local"): 0.08,
    ("local", "voyage"): 0.08,
    ("voyage", "local"): 0.08,
    ("openai", "voyage"): 0.05,
    ("voyage", "openai"): 0.05,
}


def _load(path: Path) -> dict:
    return json.loads(path.read_text())


def main() -> int:
    snap_dir = Path(__file__).resolve().parent / "benchmark_snapshots"
    snaps = sorted(snap_dir.glob("benchmark_gate_*.json"))
    if len(snaps) < 2:
        print("trend=insufficient_data")
        return 0

    prev = _load(snaps[-2])
    curr = _load(snaps[-1])
    prev_m = prev.get("metrics", {})
    curr_m = curr.get("metrics", {})

    prev_provider = str(prev.get("embedding_provider", "unknown"))
    curr_provider = str(curr.get("embedding_provider", "unknown"))
    tolerance = PROVIDER_PAIR_DELTA_TOLERANCE.get((prev_provider, curr_provider), DELTA_EPS)

    regressions = []
    print(f"prev={snaps[-2].name}")
    print(f"curr={snaps[-1].name}")
    print(f"provider_pair={prev_provider}->{curr_provider} tolerance={tolerance:.6f}")

    for key in METRICS:
        p = float(prev_m.get(key, 0.0))
        c = float(curr_m.get(key, 0.0))
        d = c - p
        sign = "+" if d >= 0 else ""
        print(f"{key}: {p:.3f} -> {c:.3f} ({sign}{d:.3f})")
        if d < -tolerance:
            regressions.append(key)

    print(f"regressions={','.join(regressions) if regressions else 'none'}")
    return 1 if regressions else 0


if __name__ == "__main__":
    raise SystemExit(main())
