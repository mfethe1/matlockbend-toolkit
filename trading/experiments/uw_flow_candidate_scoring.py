"""UnusualWhales flow -> feature extraction -> candidate scoring.

Goal
- Pull recent flow alerts ("whale" threshold via min_premium)
- Aggregate by ticker
- Extract simple, inspectable features
- Produce a ranked list of tickers to investigate (NOT auto-trading)

Usage
  python -m trading.experiments.uw_flow_candidate_scoring \
    --min-premium 100000 --limit 200 --top 20

Env
  UNUSUAL_WHALES_API_KEY recommended.

Output
  Prints JSON to stdout (for piping) and a short human summary.
"""

from __future__ import annotations

import argparse
import json
import math
import os
from collections import defaultdict
from dataclasses import dataclass, asdict
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional, Tuple

from trading.unusual_whales import UnusualWhalesClient, _to_float


def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def _norm_ticker(raw: Any) -> str:
    if raw is None:
        return ""
    return str(raw).upper().strip()


def _safe_div(a: float, b: float) -> float:
    return a / b if b else 0.0


def _log10p(x: float) -> float:
    # log10(1+x) for scale stability
    return math.log10(1.0 + max(0.0, x))


@dataclass
class TickerFeatures:
    ticker: str
    trades: int
    total_premium: float
    call_premium: float
    put_premium: float
    call_share: float
    ask_premium: float
    bid_premium: float
    ask_share: float
    avg_premium: float
    max_premium: float


@dataclass
class ScoredCandidate:
    ticker: str
    score: float
    features: TickerFeatures


def extract_features(trades: List[Dict[str, Any]]) -> Optional[TickerFeatures]:
    if not trades:
        return None

    ticker = _norm_ticker(
        trades[0].get("ticker")
        or trades[0].get("ticker_symbol")
        or trades[0].get("symbol")
    )
    if not ticker:
        return None

    total_premium = 0.0
    call_premium = 0.0
    put_premium = 0.0
    ask_premium = 0.0
    bid_premium = 0.0
    premiums: List[float] = []

    for t in trades:
        prem = _to_float(t.get("total_premium", None))
        if prem == 0.0:
            prem = _to_float(t.get("premium", 0.0))

        typ = str(t.get("type") or t.get("option_type") or "").upper()
        a = _to_float(t.get("total_ask_side_prem", 0.0))
        b = _to_float(t.get("total_bid_side_prem", 0.0))

        total_premium += prem
        premiums.append(prem)
        ask_premium += a
        bid_premium += b

        if typ == "CALL":
            call_premium += prem
        elif typ == "PUT":
            put_premium += prem

    trades_n = len(trades)
    max_premium = max(premiums) if premiums else 0.0
    avg_premium = _safe_div(total_premium, trades_n)

    call_share = _safe_div(call_premium, (call_premium + put_premium))
    ask_share = _safe_div(ask_premium, (ask_premium + bid_premium))

    return TickerFeatures(
        ticker=ticker,
        trades=trades_n,
        total_premium=total_premium,
        call_premium=call_premium,
        put_premium=put_premium,
        call_share=call_share,
        ask_premium=ask_premium,
        bid_premium=bid_premium,
        ask_share=ask_share,
        avg_premium=avg_premium,
        max_premium=max_premium,
    )


def score_candidate(f: TickerFeatures) -> float:
    """Heuristic score [0..100+] for investigation priority.

    Components (each roughly 0..1 scaled then weighted):
    - Size: log10(total_premium) scaled
    - Concentration: max_premium / total_premium
    - Direction proxy: call_share distance from 0.5 (ignores puts/calls context)
    - Aggression proxy: ask_share distance from 0.5
    - Breadth: trades count (log scaled)

    NOTE: This is a *ranking* heuristic for human review.
    """

    size = min(1.0, _log10p(f.total_premium) / 6.0)  # ~ up to 1 around $1M
    breadth = min(1.0, math.log1p(f.trades) / math.log(1 + 200))

    concentration = _safe_div(f.max_premium, f.total_premium)
    concentration = max(0.0, min(1.0, concentration))

    direction = abs(f.call_share - 0.5) * 2.0  # 0..1
    aggression = abs(f.ask_share - 0.5) * 2.0  # 0..1

    score = (
        35.0 * size
        + 15.0 * breadth
        + 15.0 * concentration
        + 20.0 * direction
        + 15.0 * aggression
    )

    return round(score, 3)


def group_by_ticker(flow: List[Dict[str, Any]]) -> Dict[str, List[Dict[str, Any]]]:
    grouped: Dict[str, List[Dict[str, Any]]] = defaultdict(list)
    for t in flow:
        ticker = _norm_ticker(t.get("ticker") or t.get("ticker_symbol") or t.get("symbol"))
        if ticker:
            grouped[ticker].append(t)
    return grouped


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--min-premium", type=float, default=100000)
    ap.add_argument("--limit", type=int, default=200)
    ap.add_argument("--top", type=int, default=20)
    ap.add_argument("--json-only", action="store_true")
    args = ap.parse_args()

    api_key = os.getenv("UNUSUAL_WHALES_API_KEY")
    if not api_key:
        raise SystemExit(
            "UNUSUAL_WHALES_API_KEY not set. Refusing to fall back to hardcoded keys."
        )

    client = UnusualWhalesClient(api_key=api_key)

    # NOTE: get_whale_trades is backed by /option-trades/flow-alerts
    flow = client.get_whale_trades(min_premium=args.min_premium)
    if args.limit and len(flow) > args.limit:
        flow = flow[: args.limit]

    grouped = group_by_ticker(flow)

    scored: List[ScoredCandidate] = []
    for ticker, trades in grouped.items():
        feats = extract_features(trades)
        if not feats:
            continue
        scored.append(ScoredCandidate(ticker=ticker, score=score_candidate(feats), features=feats))

    scored.sort(key=lambda x: x.score, reverse=True)
    top = scored[: args.top]

    payload = {
        "generated_at": _now_iso(),
        "min_premium": args.min_premium,
        "limit": args.limit,
        "tickers": [
            {
                "ticker": c.ticker,
                "score": c.score,
                "features": asdict(c.features),
            }
            for c in top
        ],
        "universe": {
            "unique_tickers": len(grouped),
            "trades_considered": len(flow),
        },
    }

    print(json.dumps(payload, indent=2, sort_keys=True))

    if not args.json_only:
        print("\nTop candidates:")
        for i, c in enumerate(top, 1):
            f = c.features
            print(
                f"{i:>2}. {c.ticker:<6} score={c.score:<6} "
                f"prem=${f.total_premium:,.0f} trades={f.trades} "
                f"call_share={f.call_share:.2f} ask_share={f.ask_share:.2f}"
            )

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
