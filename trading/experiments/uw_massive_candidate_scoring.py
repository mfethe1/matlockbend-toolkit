"""Experiment: UnusualWhales flow -> feature extraction -> candidate scoring -> Massive strike suggestion.

Goal
- Turn raw UW flow alerts into a small ranked list of tickers with directional bias.
- For top candidates, use Massive snapshots to suggest a representative contract near a target delta.

This is intentionally *prototype-grade* and bounded (small N) so it can run inside an hourly cron.

Run:
  python -m trading.experiments.uw_massive_candidate_scoring --limit 200 --top 5

Outputs JSON to stdout (and optionally to --out).
"""

from __future__ import annotations

import argparse
import json
import math
from collections import defaultdict
from dataclasses import asdict, dataclass
from datetime import datetime, timedelta
from typing import Any, Dict, List, Optional, Tuple

from trading.config import config
from trading.massive_client import MassiveClient
from trading.unusual_whales import UnusualWhalesClient, _to_float


@dataclass
class TickerAgg:
    ticker: str
    trade_count: int
    total_premium: float
    bull_premium: float
    bear_premium: float
    bull_ratio: float
    direction: str  # BULLISH/BEARISH/NEUTRAL
    direction_confidence: float
    score: float


def infer_trade_bullish(trade: Dict[str, Any]) -> Optional[bool]:
    """Infer whether a UW trade implies bullish direction.

    Logic mirrors trading.unusual_whales.analyze_flow_sentiment().
    Returns True (bullish), False (bearish), or None (unknown).
    """

    option_type = (trade.get("type") or trade.get("option_type") or "")
    option_type = str(option_type).upper().strip()

    ask_prem = _to_float(trade.get("total_ask_side_prem", 0))
    bid_prem = _to_float(trade.get("total_bid_side_prem", 0))

    if (ask_prem != 0.0) or (bid_prem != 0.0):
        if ask_prem > bid_prem:
            return option_type == "CALL"
        if bid_prem > ask_prem:
            return option_type == "PUT"
        return None

    sentiment_field = str(trade.get("sentiment", "")).upper().strip()
    if not sentiment_field:
        return None

    if option_type == "CALL" and sentiment_field in {"BULLISH", "BUY"}:
        return True
    if option_type == "PUT" and sentiment_field in {"BEARISH", "SELL", "SHORT"}:
        return False

    return None


def score_ticker_agg(
    *,
    trade_count: int,
    total_premium: float,
    bull_premium: float,
    bear_premium: float,
) -> Tuple[str, float, float, float]:
    """Return (direction, direction_confidence, bull_ratio, score).

    Score is a bounded heuristic 0-100 built from:
    - log trade_count
    - log abs(total_premium)
    - directional concentration (premium split)
    """

    prem_sum = bull_premium + bear_premium
    bull_ratio = (bull_premium / prem_sum) if prem_sum > 0 else 0.5

    if bull_ratio > 0.6:
        direction = "BULLISH"
        direction_conf = bull_ratio
    elif bull_ratio < 0.4:
        direction = "BEARISH"
        direction_conf = 1.0 - bull_ratio
    else:
        direction = "NEUTRAL"
        direction_conf = 0.5

    # Trade count: 0..40
    tc_score = min(40.0, math.log1p(trade_count) / math.log(1 + 200) * 40.0)

    # Premium magnitude: 0..40 (1e4 -> ~10, 1e6 -> ~40)
    prem_score = min(40.0, math.log10(1.0 + abs(total_premium)) / 6.0 * 40.0)

    # Direction: 0..20
    dir_score = max(0.0, (direction_conf - 0.5) / 0.5) * 20.0

    score = tc_score + prem_score + dir_score
    score = max(0.0, min(100.0, score))

    return direction, direction_conf, bull_ratio, score


def choose_expiration_window(*, min_dte: int = 7, max_dte: int = 21) -> Tuple[str, str]:
    now = datetime.now()
    gte = (now + timedelta(days=min_dte)).date().isoformat()
    lte = (now + timedelta(days=max_dte)).date().isoformat()
    return gte, lte


def suggest_contract_near_delta(
    massive: MassiveClient,
    ticker: str,
    *,
    direction: str,
    target_delta: float = 0.30,
    min_dte: int = 7,
    max_dte: int = 21,
    max_strikes_to_probe: int = 25,
    strike_band_pct: float = 0.10,
) -> Optional[Dict[str, Any]]:
    """Pick one contract near target delta using a bounded number of snapshot calls."""

    quote = massive.get_stock_quote(ticker)
    if not quote:
        return None

    spot = float(quote.get("day", {}).get("c", 0.0) or 0.0)
    if spot <= 0:
        return None

    option_type = "call" if direction == "BULLISH" else "put" if direction == "BEARISH" else "call"

    exp_gte, exp_lte = choose_expiration_window(min_dte=min_dte, max_dte=max_dte)
    chain = massive.get_options_chain(ticker, expiration_gte=exp_gte, expiration_lte=exp_lte)
    if not chain:
        return None

    # Choose the nearest expiration in-window
    expirations = sorted({c.get("expiration_date") for c in chain if c.get("expiration_date")})
    if not expirations:
        return None

    chosen_exp = expirations[0]

    # Filter contracts
    low = spot * (1 - strike_band_pct)
    high = spot * (1 + strike_band_pct)

    candidates = []
    for c in chain:
        if c.get("expiration_date") != chosen_exp:
            continue
        if c.get("contract_type", "").lower() != option_type:
            continue
        strike = float(c.get("strike_price") or 0.0)
        if strike <= 0:
            continue
        if not (low <= strike <= high):
            continue
        candidates.append((abs(strike - spot), strike, c))

    candidates.sort(key=lambda x: x[0])
    candidates = candidates[:max_strikes_to_probe]
    if not candidates:
        return None

    best = None
    best_diff = 1e9

    for _, strike, contract in candidates:
        greeks = massive.get_greeks(ticker, strike, chosen_exp, option_type)
        if not greeks:
            continue
        delta = abs(float(greeks.get("delta") or 0.0))
        diff = abs(delta - target_delta)
        if diff < best_diff:
            best_diff = diff
            best = {
                "ticker": ticker,
                "spot": spot,
                "direction": direction,
                "option_type": option_type,
                "expiration": chosen_exp,
                "strike": strike,
                "target_delta": target_delta,
                "delta": greeks.get("delta"),
                "implied_volatility": greeks.get("implied_volatility"),
                "theta": greeks.get("theta"),
                "vega": greeks.get("vega"),
                "gamma": greeks.get("gamma"),
                "last_quote": greeks.get("last_quote"),
                "delta_diff": best_diff,
            }

    return best


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--limit", type=int, default=200, help="UW whale trades fetch limit")
    ap.add_argument("--min-premium", type=float, default=100000.0, help="UW min_premium filter")
    ap.add_argument("--top", type=int, default=5)
    ap.add_argument("--out", type=str, default="", help="Optional path to write JSON output")
    args = ap.parse_args()

    uw = UnusualWhalesClient(config.unusual_whales_api_key, base_url=config.unusual_whales_base_url)
    massive = MassiveClient(config.massive_api_key, base_url=config.massive_base_url)

    trades = uw.get_whale_trades(min_premium=args.min_premium)

    # Aggregate
    agg: Dict[str, Dict[str, float]] = defaultdict(lambda: {"count": 0, "total": 0.0, "bull": 0.0, "bear": 0.0})

    for t in trades[: max(0, args.limit)]:
        ticker = (t.get("ticker") or t.get("ticker_symbol") or t.get("symbol") or "").upper().strip()
        if not ticker:
            continue

        premium = _to_float(t.get("total_premium", None))
        if premium == 0.0:
            premium = _to_float(t.get("premium", 0.0))

        is_bullish = infer_trade_bullish(t)
        agg[ticker]["count"] += 1
        agg[ticker]["total"] += premium
        if is_bullish is True:
            agg[ticker]["bull"] += premium
        elif is_bullish is False:
            agg[ticker]["bear"] += premium
        else:
            # Unknown direction: split evenly so it doesn't distort ratios
            agg[ticker]["bull"] += premium * 0.5
            agg[ticker]["bear"] += premium * 0.5

    rows: List[TickerAgg] = []
    for ticker, a in agg.items():
        direction, dir_conf, bull_ratio, score = score_ticker_agg(
            trade_count=int(a["count"]),
            total_premium=float(a["total"]),
            bull_premium=float(a["bull"]),
            bear_premium=float(a["bear"]),
        )
        rows.append(
            TickerAgg(
                ticker=ticker,
                trade_count=int(a["count"]),
                total_premium=float(a["total"]),
                bull_premium=float(a["bull"]),
                bear_premium=float(a["bear"]),
                bull_ratio=bull_ratio,
                direction=direction,
                direction_confidence=dir_conf,
                score=score,
            )
        )

    rows.sort(key=lambda r: r.score, reverse=True)
    top = rows[: max(0, args.top)]

    suggestions = []
    for r in top:
        s = suggest_contract_near_delta(massive, r.ticker, direction=r.direction)
        if s:
            suggestions.append(s)

    payload = {
        "asof": datetime.now().isoformat(),
        "uw": {"min_premium": args.min_premium, "limit": args.limit, "n_trades": len(trades)},
        "ranked": [asdict(r) for r in top],
        "contract_suggestions": suggestions,
    }

    # Flush metrics so hourly jobs persist http timings/error rates
    uw.flush_metrics()
    massive.flush_metrics()

    out = json.dumps(payload, indent=2, sort_keys=True, default=str)
    print(out)

    if args.out:
        with open(args.out, "w") as f:
            f.write(out)


if __name__ == "__main__":
    main()
