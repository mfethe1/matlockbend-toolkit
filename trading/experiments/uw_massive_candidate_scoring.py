#!/usr/bin/env python3
"""
Weekend toolstack lab experiment:
UnusualWhales flow -> candidate extraction -> Massive greeks/IV enrichment -> score ranking.
"""

from __future__ import annotations

import argparse
import json
import math
from collections import defaultdict
from dataclasses import dataclass, asdict
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional

from trading.config import config as trading_config
from trading.massive_client import MassiveClient
from trading.unusual_whales import UnusualWhalesClient


@dataclass
class Candidate:
    ticker: str
    option_type: str
    strike: float
    expiry: str
    trade_count: int
    total_premium: float
    ask_premium: float
    bid_premium: float
    flow_direction: str
    flow_score: float
    delta: Optional[float]
    gamma: Optional[float]
    theta: Optional[float]
    vega: Optional[float]
    implied_volatility: Optional[float]
    spread_pct: Optional[float]
    market_score: float
    final_score: float


def _to_float(v: Any, default: float = 0.0) -> float:
    if v is None:
        return default
    if isinstance(v, (int, float)):
        return float(v)
    try:
        return float(str(v).replace(",", "").strip())
    except Exception:
        return default


def _flow_direction(option_type: str, ask_prem: float, bid_prem: float) -> str:
    option_type = option_type.upper()
    if ask_prem > bid_prem:
        return "BULLISH" if option_type == "CALL" else "BEARISH"
    if bid_prem > ask_prem:
        return "BEARISH" if option_type == "CALL" else "BULLISH"
    return "NEUTRAL"


def _norm(value: float, lo: float, hi: float) -> float:
    if hi <= lo:
        return 0.0
    return max(0.0, min(1.0, (value - lo) / (hi - lo)))


def build_candidates(uw: UnusualWhalesClient, massive: MassiveClient, limit: int) -> List[Candidate]:
    flow = uw.get_whale_trades(min_premium=50_000)
    grouped: Dict[tuple, Dict[str, float]] = defaultdict(lambda: {
        "trade_count": 0,
        "total_premium": 0.0,
        "ask_premium": 0.0,
        "bid_premium": 0.0,
    })

    for t in flow:
        ticker = str(t.get("ticker") or "").upper().strip()
        option_type = str(t.get("type") or "").upper().strip()
        strike = _to_float(t.get("strike"))
        expiry = str(t.get("expiry") or "").strip()
        if not (ticker and option_type in {"CALL", "PUT"} and strike > 0 and len(expiry) == 10):
            continue

        key = (ticker, option_type, strike, expiry)
        g = grouped[key]
        g["trade_count"] += 1
        g["total_premium"] += _to_float(t.get("total_premium"))
        g["ask_premium"] += _to_float(t.get("total_ask_side_prem"))
        g["bid_premium"] += _to_float(t.get("total_bid_side_prem"))

    candidates: List[Candidate] = []
    for (ticker, option_type, strike, expiry), g in grouped.items():
        total_prem = g["total_premium"]
        ask_prem = g["ask_premium"]
        bid_prem = g["bid_premium"]

        # Flow score [0,1]: premium size + ask/bid imbalance + repeat prints
        prem_component = _norm(math.log1p(total_prem), math.log1p(50_000), math.log1p(3_000_000))
        imbalance = abs(ask_prem - bid_prem) / (ask_prem + bid_prem) if (ask_prem + bid_prem) > 0 else 0.0
        repeat_component = _norm(g["trade_count"], 1, 6)
        flow_score = 0.55 * prem_component + 0.30 * imbalance + 0.15 * repeat_component

        snap = massive.get_greeks(ticker, strike, expiry, option_type.lower())
        if snap:
            delta = _to_float(snap.get("delta"), 0.0)
            gamma = _to_float(snap.get("gamma"), 0.0)
            theta = _to_float(snap.get("theta"), 0.0)
            vega = _to_float(snap.get("vega"), 0.0)
            iv = _to_float(snap.get("implied_volatility"), 0.0)
            spread_pct = _to_float(snap.get("spread_pct"), 1.0)

            delta_fit = 1.0 - min(1.0, abs(abs(delta) - 0.35) / 0.35)  # prefer ~0.35 delta structures
            iv_component = _norm(iv, 0.20, 0.90)
            spread_component = 1.0 - _norm(spread_pct, 0.03, 0.25)
            market_score = 0.45 * delta_fit + 0.30 * iv_component + 0.25 * spread_component
        else:
            delta = gamma = theta = vega = iv = spread_pct = None
            market_score = 0.0

        final_score = 100.0 * (0.60 * flow_score + 0.40 * market_score)

        candidates.append(
            Candidate(
                ticker=ticker,
                option_type=option_type,
                strike=strike,
                expiry=expiry,
                trade_count=int(g["trade_count"]),
                total_premium=round(total_prem, 2),
                ask_premium=round(ask_prem, 2),
                bid_premium=round(bid_prem, 2),
                flow_direction=_flow_direction(option_type, ask_prem, bid_prem),
                flow_score=round(flow_score, 4),
                delta=delta,
                gamma=gamma,
                theta=theta,
                vega=vega,
                implied_volatility=iv,
                spread_pct=spread_pct,
                market_score=round(market_score, 4),
                final_score=round(final_score, 2),
            )
        )

    candidates.sort(key=lambda c: c.final_score, reverse=True)
    return candidates[:limit]


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--limit", type=int, default=10)
    parser.add_argument("--out", type=str, required=True)
    args = parser.parse_args()

    uw = UnusualWhalesClient(api_key=trading_config.unusual_whales_api_key)
    massive = MassiveClient(api_key=trading_config.massive_api_key)

    started = datetime.now().isoformat()
    top = build_candidates(uw, massive, limit=args.limit)
    finished = datetime.now().isoformat()

    payload = {
        "experiment": "uw_flow_to_massive_scoring_v1",
        "started_at": started,
        "finished_at": finished,
        "candidate_count": len(top),
        "candidates": [asdict(c) for c in top],
        "scoring": {
            "final_score": "100 * (0.60*flow_score + 0.40*market_score)",
            "flow_score": "0.55*premium_size + 0.30*ask_bid_imbalance + 0.15*repeat_prints",
            "market_score": "0.45*delta_fit + 0.30*iv_component + 0.25*spread_component",
        },
    }

    out_path = Path(args.out)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(payload, indent=2), encoding="utf-8")

    print(f"Wrote {out_path}")
    print(f"Top candidate: {top[0].ticker} {top[0].option_type} {top[0].strike} {top[0].expiry} score={top[0].final_score}" if top else "No candidates")

    uw.flush_metrics()
    massive.flush_metrics()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
