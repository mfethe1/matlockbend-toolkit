"""UW flow → scored watchlist artifact.

Weekend toolstack pressure-test.

This wraps `uw_flow_candidate_scoring.score_flow_candidates` and emits:
- a filtered watchlist (exclude index/ETF tickers by default)
- a compact JSON payload suitable for downstream chain/greeks checks

Run:
  python3 trading/experiments/uw_flow_watchlist.py --min-premium 100000 --limit 200 --top 25 \
    --out-json /tmp/uw_watchlist.json

Notes:
- This is intentionally lightweight and deterministic.
- Filtering is heuristic; tune `--exclude` as needed.
"""

from __future__ import annotations

import argparse
import json
from datetime import datetime, timezone
from typing import Any, Dict, List

import os
import sys

# Allow running as a script from repo root (or anywhere)
_THIS_DIR = os.path.dirname(os.path.abspath(__file__))
_REPO_ROOT = os.path.abspath(os.path.join(_THIS_DIR, "..", ".."))
if _REPO_ROOT not in sys.path:
    sys.path.insert(0, _REPO_ROOT)

from trading.experiments.uw_flow_candidate_scoring import score_flow_candidates


DEFAULT_EXCLUDE = {
    # broad indices / index options
    "SPX",
    "SPXW",
    "RUT",
    "RUTW",
    "NDX",
    "VIX",
    # very broad ETFs (often dominate flow; keep optional)
    "SPY",
    "QQQ",
    "IWM",
    "DIA",
}


def build_watchlist(*, min_premium: float, limit: int, top: int, exclude: set[str]) -> Dict[str, Any]:
    raw = score_flow_candidates(min_premium=min_premium, limit=limit)

    kept: List[Dict[str, Any]] = []
    for row in raw["ranked"]:
        ticker = row.get("ticker")
        if not ticker or ticker in exclude:
            continue
        kept.append(
            {
                "ticker": ticker,
                "score": row.get("score"),
                "total_premium": row["features"].get("total_premium"),
                "net_premium": row["features"].get("net_premium"),
                "trade_count": row["features"].get("trade_count"),
                "soonest_dte": row["features"].get("soonest_dte"),
            }
        )
        if len(kept) >= top:
            break

    now = datetime.now(timezone.utc)
    return {
        "asof_utc": now.isoformat(),
        "source": "unusualwhales_flow_alerts",
        "input": raw.get("input"),
        "exclude": sorted(exclude),
        "watchlist": kept,
    }


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--min-premium", type=float, default=100000)
    ap.add_argument("--limit", type=int, default=200)
    ap.add_argument("--top", type=int, default=25)
    ap.add_argument("--exclude", action="append", default=[])
    ap.add_argument("--include-default-exclude", action="store_true", default=True)
    ap.add_argument("--no-default-exclude", dest="include_default_exclude", action="store_false")
    ap.add_argument("--out-json", type=str, required=True)
    args = ap.parse_args()

    exclude = set(args.exclude)
    if args.include_default_exclude:
        exclude |= set(DEFAULT_EXCLUDE)

    payload = build_watchlist(
        min_premium=args.min_premium,
        limit=args.limit,
        top=args.top,
        exclude=exclude,
    )

    with open(args.out_json, "w", encoding="utf-8") as f:
        json.dump(payload, f, indent=2, sort_keys=True)

    print(f"Wrote {args.out_json}")
    for row in payload["watchlist"][:10]:
        print(
            f"{row['ticker']:>6}  score={row['score']:>6}  prem=${row['total_premium']:.0f}  net=${row['net_premium']:.0f}  trades={row['trade_count']}"
        )


if __name__ == "__main__":
    main()
