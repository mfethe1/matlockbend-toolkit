"""UW Flow → Candidate Scoring (prototype)

Goal
----
Take raw UnusualWhales flow alerts for a small ticker set and compute a few
simple, *explainable* features that help prioritize names for deeper options
structure selection (Massive) + eventual execution logic.

This script is intentionally lightweight (no DB). It outputs a JSON report you
can diff/run hourly.

Usage
-----
  python trading/experiments/uw_flow_candidate_scoring.py --tickers SPY,QQQ,AAPL,TSLA,NVDA --limit 200

Notes
-----
- Designed to run safely in <1 minute for ~5-20 tickers (rate-limited).
- Handles mixed payload shapes (v3 fields + some legacy fields) by best-effort
  coercion.
"""

from __future__ import annotations

import argparse
import json
import math
import time
from dataclasses import dataclass, asdict
from pathlib import Path
from typing import Any, Dict, List, Tuple

from trading.config import config
from trading.unusual_whales import UnusualWhalesClient, _to_float


@dataclass
class FlowFeatures:
    ticker: str
    trades: int

    # premium (usd)
    ask_premium: float
    bid_premium: float
    mid_premium: float
    net_ask_minus_bid: float

    # directional-ish
    call_premium: float
    put_premium: float
    call_put_premium_ratio: float

    # concentration
    top_trade_premium: float
    top_trade_share: float

    # score outputs
    uw_confirmation_score: float
    candidate_score: float


def _extract_premiums(trade: Dict[str, Any]) -> Tuple[float, float, float]:
    """Return (ask_prem, bid_prem, total_prem) for a trade."""

    ask_prem = _to_float(trade.get("total_ask_side_prem", 0))
    bid_prem = _to_float(trade.get("total_bid_side_prem", 0))

    total_prem = _to_float(trade.get("total_premium", 0))
    if total_prem == 0.0:
        total_prem = _to_float(trade.get("premium", 0))

    # Some payloads include ask/bid but not total; approximate.
    if total_prem == 0.0 and (ask_prem or bid_prem):
        total_prem = ask_prem + bid_prem

    return ask_prem, bid_prem, total_prem


def _is_call(trade: Dict[str, Any]) -> bool:
    t = str(trade.get("type") or trade.get("option_type") or "").upper().strip()
    return t == "CALL"


def _safe_ratio(num: float, den: float, default: float = 0.0) -> float:
    if den == 0:
        return default
    return num / den


def compute_features(uw: UnusualWhalesClient, ticker: str, limit: int) -> FlowFeatures:
    flow = uw.get_options_flow(ticker, limit=limit)

    ask_prem = 0.0
    bid_prem = 0.0
    mid_prem = 0.0
    call_prem = 0.0
    put_prem = 0.0
    prem_list: List[float] = []

    for tr in flow:
        a, b, total = _extract_premiums(tr)
        ask_prem += a
        bid_prem += b

        # if neither side given, treat as mid/unknown
        if (a == 0.0) and (b == 0.0):
            mid_prem += total

        if _is_call(tr):
            call_prem += total
        else:
            put_prem += total

        prem_list.append(total)

    prem_list.sort(reverse=True)
    top_trade_premium = prem_list[0] if prem_list else 0.0
    total_premium = ask_prem + bid_prem + mid_prem
    top_trade_share = _safe_ratio(top_trade_premium, total_premium, default=0.0)

    net_ask_minus_bid = ask_prem - bid_prem

    # Use existing UW confirmation score as a component.
    uw_score = uw.get_confirmation_score(ticker)

    # Candidate score: simple weighted blend
    # - prefer strong net ask-side premium (buying pressure proxy)
    # - prefer higher UW confirmation
    # - penalize if flow is extremely concentrated in 1 trade (could be noise/hedge)
    # Values are intentionally heuristic; tune later.

    net_component = 0.0
    if total_premium > 0:
        net_component = 50.0 * (net_ask_minus_bid / total_premium)  # [-50, +50]

    concentration_penalty = 20.0 * max(0.0, top_trade_share - 0.35) / 0.65  # up to ~20

    candidate_score = 0.55 * uw_score + 0.45 * (50.0 + net_component) - concentration_penalty
    candidate_score = max(0.0, min(100.0, candidate_score))

    call_put_ratio = _safe_ratio(call_prem, put_prem, default=math.inf if call_prem > 0 else 0.0)

    return FlowFeatures(
        ticker=ticker,
        trades=len(flow),
        ask_premium=ask_prem,
        bid_premium=bid_prem,
        mid_premium=mid_prem,
        net_ask_minus_bid=net_ask_minus_bid,
        call_premium=call_prem,
        put_premium=put_prem,
        call_put_premium_ratio=call_put_ratio,
        top_trade_premium=top_trade_premium,
        top_trade_share=top_trade_share,
        uw_confirmation_score=uw_score,
        candidate_score=candidate_score,
    )


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--tickers", required=True, help="Comma-separated tickers")
    ap.add_argument("--limit", type=int, default=200)
    ap.add_argument("--out", default="trading/experiments/uw_flow_candidate_scoring.json")
    args = ap.parse_args()

    tickers = [t.strip().upper() for t in args.tickers.split(",") if t.strip()]

    uw = UnusualWhalesClient(api_key=config.unusual_whales_api_key, base_url=config.unusual_whales_base_url)

    t0 = time.time()
    rows: List[FlowFeatures] = []
    for t in tickers:
        rows.append(compute_features(uw, t, limit=args.limit))

    uw.flush_metrics()

    rows.sort(key=lambda r: r.candidate_score, reverse=True)

    out = {
        "generated_at": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
        "tickers": tickers,
        "limit": args.limit,
        "elapsed_s": round(time.time() - t0, 3),
        "rows": [asdict(r) for r in rows],
    }

    out_path = Path(args.out)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(out, indent=2, sort_keys=True))

    print(json.dumps(out, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
