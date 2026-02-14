"""UW Flow → Feature extraction → candidate scoring.

Goal: take UnusualWhales flow alerts and produce a ranked list of tickers with
simple, explainable features.

Usage:
  python -m trading.experiments.uw_flow_rank --min-premium 50000 --limit 200

Env:
  UNUSUALWHALES_API_KEY (preferred)
  UNUSUALWHALES_BASE_URL (optional)

This script intentionally keeps scoring simple and debuggable.
"""

from __future__ import annotations

import argparse
import json
import math
import os
from collections import defaultdict
from dataclasses import dataclass, asdict
from datetime import datetime
from typing import Any, Dict, List, Tuple


def _load_simple_env(path: str) -> None:
    """Minimal .env loader (KEY=VALUE per line). Does not override existing env vars."""
    try:
        if not os.path.exists(path):
            return
        with open(path, "r") as f:
            for raw in f:
                line = raw.strip()
                if not line or line.startswith("#") or "=" not in line:
                    continue
                k, v = line.split("=", 1)
                k = k.strip()
                v = v.strip().strip('"').strip("'")
                if k and k not in os.environ:
                    os.environ[k] = v
    except Exception:
        return


def _to_float(v: Any, default: float = 0.0) -> float:
    if v is None:
        return default
    if isinstance(v, (int, float)):
        return float(v)
    try:
        return float(str(v).replace(",", "").strip())
    except Exception:
        return default


def _ticker_from_trade(t: Dict[str, Any]) -> str:
    return str(
        t.get("ticker")
        or t.get("ticker_symbol")
        or t.get("symbol")
        or ""
    ).upper().strip()


def _option_type(t: Dict[str, Any]) -> str:
    return str(t.get("type") or t.get("option_type") or "").upper().strip()


def _signed_premium(t: Dict[str, Any]) -> Tuple[float, str]:
    """Infer signed premium using ask/bid dominance + option type.

    Returns (signed_premium, direction_label)
    direction_label in {"bullish","bearish","unknown"}

    Heuristic:
      - If ask_prem > bid_prem → treated as buyer-initiated.
         * CALL buy = bullish, PUT buy = bearish
      - If bid_prem > ask_prem → treated as seller-initiated.
         * CALL sell = bearish (selling calls), PUT sell = bullish (selling puts)
      - Else unknown

    Premium used:
      Prefer total_premium; fallback to premium.
    """

    prem = _to_float(t.get("total_premium"), 0.0)
    if prem == 0.0:
        prem = _to_float(t.get("premium"), 0.0)

    ask = _to_float(t.get("total_ask_side_prem"), 0.0)
    bid = _to_float(t.get("total_bid_side_prem"), 0.0)

    opt = _option_type(t)

    # If ask/bid not present, we can't infer reliably.
    if ask == 0.0 and bid == 0.0:
        return 0.0, "unknown"

    if ask > bid:
        # buyer-initiated
        if opt == "CALL":
            return abs(prem), "bullish"
        if opt == "PUT":
            return -abs(prem), "bearish"
        return 0.0, "unknown"

    if bid > ask:
        # seller-initiated
        if opt == "CALL":
            return -abs(prem), "bearish"
        if opt == "PUT":
            return abs(prem), "bullish"
        return 0.0, "unknown"

    return 0.0, "unknown"


@dataclass
class TickerFeatures:
    ticker: str
    trade_count: int
    bullish_trades: int
    bearish_trades: int
    net_premium: float
    gross_premium: float
    dominance: float  # [-1, 1]
    score: float


def _safe_log1p(x: float) -> float:
    return math.log(1.0 + max(0.0, x))


def score_ticker(trade_count: int, net_premium: float, gross_premium: float) -> float:
    """Simple score: emphasizes magnitude + conviction.

    - size_term: log(gross_premium)
    - activity_term: log(trade_count)
    - direction_term: net / gross (bounded)

    Produces a signed score where positive means net-bullish.
    """

    if gross_premium <= 0.0:
        return 0.0

    size_term = _safe_log1p(gross_premium)
    activity_term = _safe_log1p(float(trade_count))
    direction = max(-1.0, min(1.0, net_premium / gross_premium))

    # Weighting chosen to be intuitive, not optimized.
    return (1.25 * size_term + 0.75 * activity_term) * direction


def rank_from_trades(trades: List[Dict[str, Any]]) -> List[TickerFeatures]:
    agg = defaultdict(lambda: {"trades": 0, "bull": 0, "bear": 0, "net": 0.0, "gross": 0.0})

    for t in trades:
        ticker = _ticker_from_trade(t)
        if not ticker:
            continue

        signed, label = _signed_premium(t)
        gross = abs(signed)

        agg[ticker]["trades"] += 1
        agg[ticker]["net"] += signed
        agg[ticker]["gross"] += gross
        if label == "bullish":
            agg[ticker]["bull"] += 1
        elif label == "bearish":
            agg[ticker]["bear"] += 1

    out: List[TickerFeatures] = []
    for ticker, a in agg.items():
        gross = float(a["gross"])
        net = float(a["net"])
        dominance = 0.0 if gross <= 0 else max(-1.0, min(1.0, net / gross))
        s = score_ticker(a["trades"], net, gross)
        out.append(
            TickerFeatures(
                ticker=ticker,
                trade_count=int(a["trades"]),
                bullish_trades=int(a["bull"]),
                bearish_trades=int(a["bear"]),
                net_premium=net,
                gross_premium=gross,
                dominance=dominance,
                score=s,
            )
        )

    out.sort(key=lambda x: abs(x.score), reverse=True)
    return out


def main() -> int:
    here = os.path.dirname(__file__)
    trading_dir = os.path.dirname(here)

    # Load local envs if present.
    _load_simple_env(os.path.join(trading_dir, ".env"))
    _load_simple_env(os.path.expanduser("~/.openclaw/trading.env"))

    from trading.unusual_whales import UnusualWhalesClient

    ap = argparse.ArgumentParser()
    ap.add_argument("--min-premium", type=float, default=50_000)
    ap.add_argument("--limit", type=int, default=200)
    ap.add_argument("--out", type=str, default="")
    args = ap.parse_args()

    api_key = os.getenv("UNUSUALWHALES_API_KEY") or os.getenv("UNUSUAL_WHALES_API_KEY")
    if not api_key:
        raise SystemExit(
            "Missing UNUSUALWHALES_API_KEY (or UNUSUAL_WHALES_API_KEY). "
            "Set it in trading/.env or ~/.openclaw/trading.env"
        )

    base_url = os.getenv("UNUSUALWHALES_BASE_URL") or "https://api.unusualwhales.com/api"

    client = UnusualWhalesClient(api_key=api_key, base_url=base_url)
    trades = client.get_whale_trades(min_premium=float(args.min_premium))

    ranked = rank_from_trades(trades)

    payload = {
        "generated_at": datetime.utcnow().isoformat() + "Z",
        "min_premium": args.min_premium,
        "input_trade_count": len(trades),
        "ranked": [asdict(r) for r in ranked[:50]],
    }

    if args.out:
        os.makedirs(os.path.dirname(os.path.abspath(args.out)), exist_ok=True)
        with open(args.out, "w") as f:
            json.dump(payload, f, indent=2)

    # Human-readable top 15
    print(f"Fetched {len(trades)} whale trades (min_premium={args.min_premium:g}).")
    print("Top 15 by |score|:")
    for r in ranked[:15]:
        direction = "BULL" if r.score > 0 else "BEAR" if r.score < 0 else "FLAT"
        print(
            f"  {r.ticker:6s} {direction:4s} score={r.score:7.3f} "
            f"dom={r.dominance:+.2f} trades={r.trade_count:3d} "
            f"gross=${r.gross_premium:,.0f} net=${r.net_premium:,.0f}"
        )

    try:
        client.flush_metrics()
    except Exception:
        pass

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
