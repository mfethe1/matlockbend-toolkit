"""UW Flow → candidate scoring experiment.

Goal: Turn raw UnusualWhales flow alerts into a ranked list of tickers with a simple,
transparent scoring function.

This is intentionally lightweight (weekend pressure-test):
- Fetch latest flow alerts with a min premium threshold
- Extract a few robust features per ticker
- Emit ranked candidates + raw feature table as JSON

Run:
  python trading/experiments/uw_flow_candidate_scoring.py --min-premium 100000 --limit 200

Env:
  requires UNUSUAL_WHALES_API_KEY in trading/.env (via trading/config.py)
"""

from __future__ import annotations

import argparse
import json
import math
from collections import defaultdict
from dataclasses import dataclass, asdict
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

import os
import sys

# Allow running as a script from repo root (or anywhere)
_THIS_DIR = os.path.dirname(os.path.abspath(__file__))
_REPO_ROOT = os.path.abspath(os.path.join(_THIS_DIR, "..", ".."))
if _REPO_ROOT not in sys.path:
    sys.path.insert(0, _REPO_ROOT)

from trading.config import config
from trading.unusual_whales import UnusualWhalesClient, _to_float


def _parse_date(value: Any) -> Optional[datetime]:
    if not value:
        return None
    if isinstance(value, datetime):
        return value
    s = str(value).strip()
    # Common UW format: 2026-02-21
    for fmt in ("%Y-%m-%d", "%Y-%m-%dT%H:%M:%S%z", "%Y-%m-%dT%H:%M:%S"):
        try:
            dt = datetime.strptime(s, fmt)
            if dt.tzinfo is None:
                dt = dt.replace(tzinfo=timezone.utc)
            return dt
        except ValueError:
            continue
    return None


def _infer_direction(trade: Dict[str, Any]) -> Optional[int]:
    """Return +1 bullish, -1 bearish, None unknown.

    Heuristic:
    - If ask/bid side premium exists, treat ask>bid as buyer-initiated.
      Buyer-initiated CALL = bullish, buyer-initiated PUT = bearish.
      Seller-initiated is inverted.
    - Else fall back to (CALL->+1, PUT->-1) which is crude but deterministic.
    """

    option_type = str(trade.get("type") or trade.get("option_type") or "").upper()
    ask_prem = _to_float(trade.get("total_ask_side_prem", 0))
    bid_prem = _to_float(trade.get("total_bid_side_prem", 0))

    if (ask_prem != 0.0) or (bid_prem != 0.0):
        if ask_prem > bid_prem:
            # buyer-initiated
            if option_type == "CALL":
                return +1
            if option_type == "PUT":
                return -1
        elif bid_prem > ask_prem:
            # seller-initiated (invert)
            if option_type == "CALL":
                return -1
            if option_type == "PUT":
                return +1
        return None

    # Fallback
    if option_type == "CALL":
        return +1
    if option_type == "PUT":
        return -1
    return None


@dataclass
class TickerFeatures:
    ticker: str
    trade_count: int
    total_premium: float
    net_premium: float
    bullish_premium: float
    bearish_premium: float
    avg_premium: float
    put_call_premium_ratio: float
    soonest_dte: Optional[int]
    expirations: int


def _compute_score(f: TickerFeatures) -> float:
    # Premium magnitude (log-scaled): 0..~
    prem_mag = math.log10(max(1.0, f.total_premium)) * 10.0

    # Directional conviction (0..20): absolute skew of net premium
    skew = abs(f.net_premium) / max(1.0, f.total_premium)
    conviction = min(20.0, skew * 20.0)

    # Breadth (0..15): number of trades
    breadth = min(15.0, f.trade_count * 0.75)

    # Near-term intent bonus (0..10): soonest expiration within 14 days
    dte_bonus = 0.0
    if f.soonest_dte is not None:
        if f.soonest_dte <= 7:
            dte_bonus = 10.0
        elif f.soonest_dte <= 14:
            dte_bonus = 6.0
        elif f.soonest_dte <= 30:
            dte_bonus = 2.0

    return prem_mag + conviction + breadth + dte_bonus


def score_flow_candidates(*, min_premium: float, limit: int) -> Dict[str, Any]:
    client = UnusualWhalesClient(config.unusual_whales_api_key)

    # Pull flow alerts with min premium; UW endpoint returns newest first.
    url_data = client.get_whale_trades(min_premium=min_premium)
    trades = url_data[:limit]

    now = datetime.now(timezone.utc)

    by_ticker: Dict[str, List[Dict[str, Any]]] = defaultdict(list)
    for t in trades:
        ticker = (
            t.get("ticker")
            or t.get("ticker_symbol")
            or t.get("symbol")
            or ""
        )
        ticker = str(ticker).upper().strip()
        if not ticker:
            continue
        by_ticker[ticker].append(t)

    features: List[TickerFeatures] = []
    for ticker, rows in by_ticker.items():
        total_prem = 0.0
        net_prem = 0.0
        bull_prem = 0.0
        bear_prem = 0.0
        expirations = set()
        soonest_dte: Optional[int] = None

        for r in rows:
            prem = _to_float(r.get("total_premium", None))
            if prem == 0.0:
                prem = _to_float(r.get("premium", 0))

            # Some payloads encode premium as negative; normalize.
            prem = abs(prem)
            total_prem += prem

            exp = _parse_date(r.get("expiration") or r.get("exp") or r.get("expiry"))
            if exp:
                expirations.add(exp.date().isoformat())
                dte = (exp - now).days
                if dte >= -1:  # allow same-day slightly negative due to tz
                    if soonest_dte is None or dte < soonest_dte:
                        soonest_dte = dte

            direction = _infer_direction(r)
            if direction == +1:
                net_prem += prem
                bull_prem += prem
            elif direction == -1:
                net_prem -= prem
                bear_prem += prem

        trade_count = len(rows)
        avg_prem = total_prem / max(1, trade_count)

        # Put/call ratio using premium buckets (bearish assumed puts-ish). This is crude,
        # but stable even if volume fields are missing.
        put_call_ratio = bear_prem / max(1.0, bull_prem)

        features.append(
            TickerFeatures(
                ticker=ticker,
                trade_count=trade_count,
                total_premium=round(total_prem, 2),
                net_premium=round(net_prem, 2),
                bullish_premium=round(bull_prem, 2),
                bearish_premium=round(bear_prem, 2),
                avg_premium=round(avg_prem, 2),
                put_call_premium_ratio=round(put_call_ratio, 4),
                soonest_dte=soonest_dte,
                expirations=len(expirations),
            )
        )

    ranked = []
    for f in features:
        ranked.append({"ticker": f.ticker, "score": round(_compute_score(f), 3), "features": asdict(f)})

    ranked.sort(key=lambda x: x["score"], reverse=True)

    client.flush_metrics()

    return {
        "asof_utc": now.isoformat(),
        "input": {"min_premium": min_premium, "limit": limit, "trades_received": len(trades)},
        "ranked": ranked,
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--min-premium", type=float, default=100000)
    ap.add_argument("--limit", type=int, default=200)
    ap.add_argument("--top", type=int, default=15)
    args = ap.parse_args()

    result = score_flow_candidates(min_premium=args.min_premium, limit=args.limit)

    print("Top candidates:")
    for row in result["ranked"][: args.top]:
        f = row["features"]
        print(
            f"{row['ticker']:>6}  score={row['score']:>6}  prem=${f['total_premium']:.0f}  net=${f['net_premium']:.0f}  trades={f['trade_count']}  soonest_dte={f['soonest_dte']}"
        )

    print("\nJSON (truncated):")
    print(json.dumps({**result, "ranked": result["ranked"][: args.top]}, indent=2)[:4000])


if __name__ == "__main__":
    main()
