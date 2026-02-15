"""UnusualWhales Flow -> Feature Extraction -> Candidate Scoring (prototype)

Goal
- Turn raw UW flow-alert payloads into a simple, inspectable scoring table.
- Output includes: direction, premium stats, IV, vol/OI ratio, and a heuristic score.

Usage
  source .venv/bin/activate
  python trading/experiments/uw_flow_candidate_scoring.py --tickers SPY,QQQ,TSLA --limit 120 --out ./tmp.json

Notes
- This is intentionally heuristic (no backtest yet).
- Score is designed to be monotonic with: confirmation_score, premium, trade_count, and vol/oi.
"""

from __future__ import annotations

import argparse
import json
from dataclasses import dataclass, asdict
from datetime import datetime
from statistics import median
from typing import Any, Dict, List, Optional, Tuple

from trading.config import config
from trading.unusual_whales import UnusualWhalesClient, _to_float
from trading.massive_client import MassiveClient


@dataclass
class FlowCandidate:
    ticker: str
    direction: str  # BULLISH/BEARISH/NEUTRAL
    score: float

    confirmation_score: float
    confidence: float

    net_premium: float
    total_premium: float
    top_trade_premium: float
    median_trade_premium: float

    trade_count: int
    volume: float
    total_size: float

    vol_oi_ratio: float
    iv: float

    # representative contract
    option_chain: Optional[str] = None
    expiry: Optional[str] = None
    strike: Optional[float] = None
    option_type: Optional[str] = None

    # spot context (best-effort)
    spot: Optional[float] = None
    moneyness_abs_pct: Optional[float] = None


def _infer_direction(trade: Dict[str, Any]) -> Optional[bool]:
    """Return True for bullish, False for bearish, None if indeterminate."""
    option_type = str(trade.get("type") or trade.get("option_type") or "").upper()
    ask_prem = _to_float(trade.get("total_ask_side_prem", 0))
    bid_prem = _to_float(trade.get("total_bid_side_prem", 0))

    # Prefer ask/bid premium to infer aggressor side.
    if (ask_prem != 0.0) or (bid_prem != 0.0):
        if ask_prem > bid_prem:
            return option_type in {"CALL", "C", "CALLS"} or option_type == "CALL"  # buying calls bullish
        if bid_prem > ask_prem:
            return option_type in {"PUT", "P", "PUTS"} or option_type == "PUT"  # selling puts bullish? but payload is ambiguous
        return None

    sentiment_field = str(trade.get("sentiment", "")).upper()
    if option_type.startswith("CALL") and sentiment_field in {"BULLISH", "BUY"}:
        return True
    if option_type.startswith("PUT") and sentiment_field in {"BEARISH", "SELL", "SHORT"}:
        return False
    return None


def _pick_rep_trade(flow: List[Dict[str, Any]]) -> Optional[Dict[str, Any]]:
    if not flow:
        return None
    # Choose the trade with the highest total_premium (fallback to premium)
    def key_fn(t: Dict[str, Any]) -> float:
        prem = _to_float(t.get("total_premium", 0))
        if prem == 0.0:
            prem = _to_float(t.get("premium", 0))
        return prem

    return max(flow, key=key_fn)


def _calc_score(
    *,
    confirmation_score: float,
    total_premium: float,
    top_trade_premium: float,
    trade_count: int,
    vol_oi_ratio: float,
    confidence: float,
) -> float:
    """Heuristic score in [0, 100]."""

    # Base: existing UW-derived confirmation score (already 0-100-ish)
    base = max(0.0, min(100.0, confirmation_score))

    # Premium boost: diminishing returns, capped
    prem_boost = min(20.0, (total_premium / 250_000.0) * 10.0 + (top_trade_premium / 500_000.0) * 10.0)

    # Activity boost: many alerts / repeated hits
    activity_boost = min(10.0, (trade_count / 50.0) * 10.0)

    # vol/oi ratio boost: typically 0-10
    voi_boost = min(10.0, max(0.0, (vol_oi_ratio - 1.0)) * 2.0)

    # Confidence boost: 0-10
    conf_boost = min(10.0, max(0.0, (confidence - 0.5)) * 20.0)

    score = base * 0.55 + prem_boost + activity_boost + voi_boost + conf_boost
    return round(max(0.0, min(100.0, score)), 2)


def analyze_ticker(
    uw: UnusualWhalesClient,
    massive: MassiveClient,
    ticker: str,
    *,
    limit: int,
    include_spot: bool,
) -> Optional[FlowCandidate]:
    flow = uw.get_options_flow(ticker, limit=limit)
    if not flow:
        return None

    sent = uw.analyze_flow_sentiment(ticker)
    confirmation_score = uw.get_confirmation_score(ticker)

    premiums: List[float] = []
    total_premium = 0.0
    top_trade_premium = 0.0

    # Aggregate net premium using inferred direction.
    net_premium = 0.0

    for t in flow:
        prem = _to_float(t.get("total_premium", 0))
        if prem == 0.0:
            prem = _to_float(t.get("premium", 0))
        premiums.append(prem)
        total_premium += prem
        top_trade_premium = max(top_trade_premium, prem)

        is_bullish = _infer_direction(t)
        if is_bullish is True:
            net_premium += prem
        elif is_bullish is False:
            net_premium -= prem

    med_prem = float(median(premiums)) if premiums else 0.0

    rep = _pick_rep_trade(flow) or {}

    trade_count = int(_to_float(rep.get("trade_count", len(flow))))
    volume = _to_float(rep.get("volume", 0))
    total_size = _to_float(rep.get("total_size", 0))
    vol_oi_ratio = _to_float(rep.get("volume_oi_ratio", 0))
    iv = _to_float(rep.get("iv_end", None)) or _to_float(rep.get("iv_start", 0))

    direction = sent.get("sentiment", "NEUTRAL")
    confidence = float(sent.get("confidence", 0.0))

    score = _calc_score(
        confirmation_score=confirmation_score,
        total_premium=total_premium,
        top_trade_premium=top_trade_premium,
        trade_count=trade_count,
        vol_oi_ratio=vol_oi_ratio,
        confidence=confidence,
    )

    spot = None
    moneyness_abs_pct = None
    strike = _to_float(rep.get("strike", None), default=0.0) or None
    if include_spot:
        quote = massive.get_stock_quote(ticker)
        if quote and quote.get("day", {}).get("c"):
            spot = _to_float(quote["day"]["c"], default=0.0) or None
            if spot and strike:
                moneyness_abs_pct = round(abs(strike - spot) / spot, 4)

    return FlowCandidate(
        ticker=ticker,
        direction=direction,
        score=score,
        confirmation_score=round(float(confirmation_score), 2),
        confidence=round(confidence, 4),
        net_premium=round(net_premium, 2),
        total_premium=round(total_premium, 2),
        top_trade_premium=round(top_trade_premium, 2),
        median_trade_premium=round(med_prem, 2),
        trade_count=trade_count,
        volume=round(volume, 2),
        total_size=round(total_size, 2),
        vol_oi_ratio=round(vol_oi_ratio, 4),
        iv=round(iv, 6),
        option_chain=rep.get("option_chain"),
        expiry=rep.get("expiry"),
        strike=strike,
        option_type=rep.get("type"),
        spot=spot,
        moneyness_abs_pct=moneyness_abs_pct,
    )


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--tickers", default="SPY,QQQ,IWM,TSLA,NVDA,AAPL,MSFT,AMZN,META,GOOGL,COIN")
    ap.add_argument("--limit", type=int, default=120)
    ap.add_argument("--out", default="")
    ap.add_argument("--no-spot", action="store_true")
    args = ap.parse_args()

    tickers = [t.strip().upper() for t in args.tickers.split(",") if t.strip()]

    uw = UnusualWhalesClient(config.unusual_whales_api_key)
    massive = MassiveClient(config.massive_api_key)

    results: List[FlowCandidate] = []
    for t in tickers:
        cand = analyze_ticker(uw, massive, t, limit=args.limit, include_spot=not args.no_spot)
        if cand:
            results.append(cand)

    # Sort by score desc
    results.sort(key=lambda c: c.score, reverse=True)

    payload = {
        "generated_at": datetime.utcnow().isoformat() + "Z",
        "tickers": tickers,
        "limit": args.limit,
        "results": [asdict(r) for r in results],
    }

    if args.out:
        with open(args.out, "w") as f:
            json.dump(payload, f, indent=2)
        print(f"Wrote {len(results)} candidates -> {args.out}")
    else:
        print(json.dumps(payload, indent=2)[:4000])

    # Avoid losing buffered metrics
    uw.flush_metrics()
    massive.flush_metrics()


if __name__ == "__main__":
    main()
