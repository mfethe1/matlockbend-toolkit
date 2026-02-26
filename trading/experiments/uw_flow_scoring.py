"""Prototype: UnusualWhales flow → feature extraction → ticker scoring.

Goal
- Convert raw flow alerts into a small, stable set of numeric features.
- Produce a per-ticker directional/attention score for downstream scanners.

This is intentionally standalone (does not modify production scanners).

Usage:
  python trading/experiments/uw_flow_scoring.py --tickers SPY QQQ COIN --limit 200

Env:
  UNUSUAL_WHALES_API_KEY (preferred)
  UNUSUALWHALES_API_KEY / UNUSUAL_WHALES_KEY (fallback)

Output:
  Prints JSON to stdout.
"""

from __future__ import annotations

import argparse
import json
import os
from dataclasses import dataclass, asdict
from typing import Any

from trading.unusual_whales import UnusualWhalesClient, _to_float


@dataclass
class FlowFeatures:
    ticker: str
    n_trades: int

    # Premium / volume
    total_premium: float
    net_premium_signed: float
    bullish_volume: float
    bearish_volume: float

    # Side inference (ask vs bid premium when available)
    ask_premium: float
    bid_premium: float

    # Option type mix
    call_premium: float
    put_premium: float

    # Derived
    bullish_ratio: float
    call_ratio: float

    # Heuristic score in [-1, +1]
    direction_score: float
    attention_score: float


def _infer_bullish_signed(trade: dict[str, Any]) -> float:
    """Return +1 bullish, -1 bearish, 0 unknown.

    Uses the same inference logic as analyze_flow_sentiment():
    - Prefer ask/bid premium (buying at ask vs selling at bid)
    - Fall back to legacy sentiment fields
    """

    option_type = (trade.get("type") or trade.get("option_type") or "")
    option_type = str(option_type).upper()

    ask_prem = _to_float(trade.get("total_ask_side_prem", 0))
    bid_prem = _to_float(trade.get("total_bid_side_prem", 0))

    if (ask_prem != 0.0) or (bid_prem != 0.0):
        if ask_prem > bid_prem:
            # buying at the ask
            if option_type == "CALL":
                return 1.0
            if option_type == "PUT":
                return -1.0
        elif bid_prem > ask_prem:
            # selling at the bid
            if option_type == "CALL":
                return -1.0
            if option_type == "PUT":
                return 1.0
        return 0.0

    sentiment_field = str(trade.get("sentiment", "")).upper()
    if not sentiment_field:
        return 0.0

    if option_type == "CALL" and sentiment_field in ["BULLISH", "BUY"]:
        return 1.0
    if option_type == "PUT" and sentiment_field in ["BEARISH", "SELL", "SHORT"]:
        return -1.0

    return 0.0


def extract_flow_features(ticker: str, trades: list[dict[str, Any]]) -> FlowFeatures:
    total_premium = 0.0
    net_premium_signed = 0.0
    bullish_volume = 0.0
    bearish_volume = 0.0
    ask_premium = 0.0
    bid_premium = 0.0
    call_premium = 0.0
    put_premium = 0.0

    for tr in trades:
        premium = _to_float(tr.get("total_premium", None))
        if premium == 0.0:
            premium = _to_float(tr.get("premium", 0))

        volume = _to_float(tr.get("volume", 0))

        option_type = (tr.get("type") or tr.get("option_type") or "")
        option_type = str(option_type).upper()

        ask_premium += _to_float(tr.get("total_ask_side_prem", 0))
        bid_premium += _to_float(tr.get("total_bid_side_prem", 0))

        if option_type == "CALL":
            call_premium += premium
        elif option_type == "PUT":
            put_premium += premium

        total_premium += premium

        signed = _infer_bullish_signed(tr)
        if signed > 0:
            bullish_volume += volume
            net_premium_signed += premium
        elif signed < 0:
            bearish_volume += volume
            net_premium_signed -= premium

    tot_vol = bullish_volume + bearish_volume
    bullish_ratio = (bullish_volume / tot_vol) if tot_vol else 0.5

    tot_type = call_premium + put_premium
    call_ratio = (call_premium / tot_type) if tot_type else 0.5

    # Direction score: blend net premium sign + bullish ratio
    # Clamp to [-1, 1].
    direction_from_ratio = (bullish_ratio - 0.5) * 2.0
    direction_from_premium = 0.0
    if total_premium > 0:
        direction_from_premium = max(-1.0, min(1.0, net_premium_signed / total_premium))

    direction_score = 0.6 * direction_from_premium + 0.4 * direction_from_ratio
    direction_score = max(-1.0, min(1.0, direction_score))

    # Attention score: log-like compression via sqrt scaling (stable across tickers)
    attention_score = (total_premium ** 0.5) if total_premium > 0 else 0.0

    return FlowFeatures(
        ticker=ticker,
        n_trades=len(trades),
        total_premium=total_premium,
        net_premium_signed=net_premium_signed,
        bullish_volume=bullish_volume,
        bearish_volume=bearish_volume,
        ask_premium=ask_premium,
        bid_premium=bid_premium,
        call_premium=call_premium,
        put_premium=put_premium,
        bullish_ratio=bullish_ratio,
        call_ratio=call_ratio,
        direction_score=direction_score,
        attention_score=attention_score,
    )


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--tickers", nargs="+", required=True)
    ap.add_argument("--limit", type=int, default=200)
    args = ap.parse_args()

    api_key = (
        os.getenv("UNUSUAL_WHALES_API_KEY")
        or os.getenv("UNUSUALWHALES_API_KEY")
        or os.getenv("UNUSUAL_WHALES_KEY")
    )
    if not api_key:
        raise SystemExit("Missing UNUSUAL_WHALES_API_KEY (or UNUSUALWHALES_API_KEY)")

    uw = UnusualWhalesClient(api_key=api_key)

    out: dict[str, Any] = {"tickers": {}, "ranked": []}

    for t in args.tickers:
        trades = uw.get_options_flow(t, limit=args.limit)
        feats = extract_flow_features(t, trades)
        out["tickers"][t] = asdict(feats)

    # Rank: high attention first, then direction magnitude
    ranked = list(out["tickers"].values())
    ranked.sort(key=lambda r: (r["attention_score"], abs(r["direction_score"])), reverse=True)
    out["ranked"] = ranked

    print(json.dumps(out, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
