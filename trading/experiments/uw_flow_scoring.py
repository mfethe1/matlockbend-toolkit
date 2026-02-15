"""UnusualWhales flow -> feature extraction -> ticker scoring.

Goal
- Turn raw UW flow alerts into a small set of interpretable features.
- Produce a simple, debuggable score per ticker (not a black box).

Run:
  python trading/experiments/uw_flow_scoring.py --tickers SPY,QQQ,COIN --limit 200

Env:
  UNUSUAL_WHALES_API_KEY (or UNUSUALWHALES_API_KEY / UNUSUAL_WHALES_KEY)

Notes
- This is intentionally conservative: we only use fields we've observed in v3 payloads.
- Any missing/unknown field is treated as 0 / skipped.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from dataclasses import dataclass, asdict
from datetime import datetime
from typing import Any

# Allow local imports when running from repo root
_repo_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if _repo_root not in sys.path:
    sys.path.append(_repo_root)

from unusual_whales import UnusualWhalesClient  # noqa: E402
from massive_client import MassiveClient  # noqa: E402
from utils.env import load_simple_env_files  # noqa: E402


def _to_float(v: Any, default: float = 0.0) -> float:
    if v is None:
        return default
    if isinstance(v, (int, float)):
        return float(v)
    try:
        return float(str(v).replace(",", "").strip())
    except (TypeError, ValueError):
        return default


def _to_int(v: Any, default: int = 0) -> int:
    return int(round(_to_float(v, default=float(default))))


@dataclass
class FlowFeatures:
    ticker: str
    n: int

    call_count: int
    put_count: int

    call_premium: float
    put_premium: float
    net_premium: float

    ask_premium: float
    bid_premium: float
    ask_ratio: float

    avg_dte: float


def extract_features(ticker: str, trades: list[dict]) -> FlowFeatures:
    call_count = put_count = 0
    call_premium = put_premium = 0.0
    ask_prem = bid_prem = 0.0
    dtes: list[float] = []

    for tr in trades:
        opt_type = str(tr.get("type") or tr.get("option_type") or "").upper()

        prem = _to_float(tr.get("total_premium"), 0.0)
        if prem == 0.0:
            prem = _to_float(tr.get("premium"), 0.0)

        ask_prem += _to_float(tr.get("total_ask_side_prem"), 0.0)
        bid_prem += _to_float(tr.get("total_bid_side_prem"), 0.0)

        # dte appears as: dte / days_to_expiration / expiration_date, depending on endpoint version
        dte = tr.get("dte")
        if dte is None:
            dte = tr.get("days_to_expiration")
        if dte is not None:
            dtes.append(_to_float(dte, 0.0))

        if opt_type == "CALL":
            call_count += 1
            call_premium += prem
        elif opt_type == "PUT":
            put_count += 1
            put_premium += prem

    n = len(trades)
    net_premium = call_premium - put_premium
    total_side = ask_prem + bid_prem
    ask_ratio = (ask_prem / total_side) if total_side else 0.0
    avg_dte = (sum(dtes) / len(dtes)) if dtes else 0.0

    return FlowFeatures(
        ticker=ticker,
        n=n,
        call_count=call_count,
        put_count=put_count,
        call_premium=call_premium,
        put_premium=put_premium,
        net_premium=net_premium,
        ask_premium=ask_prem,
        bid_premium=bid_prem,
        ask_ratio=ask_ratio,
        avg_dte=avg_dte,
    )


def score(features: FlowFeatures, *, price_change_pct: float | None) -> dict:
    """Simple scoring function.

    Interpretation
    - Positive score => flow skew bullish
    - Negative score => flow skew bearish

    Components (kept small and readable):
    - premium_component: signed by net_premium, log-scaled
    - ask_component: how aggressively it prints at ask vs bid
    - put_call_component: puts dominating counts slightly penalizes
    - contrarian_component: if price up but net_premium bearish, boost magnitude (possible fade setup)
    """

    import math

    net = features.net_premium
    premium_component = 0.0
    if net != 0:
        premium_component = math.copysign(math.log10(1 + abs(net)), net)

    ask_component = (features.ask_ratio - 0.5) * 2.0  # [-1, 1]

    pc = features.put_count
    cc = features.call_count
    put_call_component = 0.0
    if (pc + cc) > 0:
        put_call_component = (cc - pc) / (pc + cc)  # [-1, 1]

    contrarian_component = 0.0
    if price_change_pct is not None and abs(price_change_pct) >= 0.5:
        # If price is up but flow is bearish, we consider it a stronger signal (and vice versa)
        if price_change_pct > 0 and net < 0:
            contrarian_component = -0.75
        elif price_change_pct < 0 and net > 0:
            contrarian_component = 0.75

    total = (
        1.25 * premium_component
        + 0.75 * ask_component
        + 0.5 * put_call_component
        + contrarian_component
    )

    return {
        "ticker": features.ticker,
        "score": float(total),
        "components": {
            "premium": float(premium_component),
            "ask": float(ask_component),
            "put_call": float(put_call_component),
            "contrarian": float(contrarian_component),
        },
        "price_change_pct": price_change_pct,
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--tickers", default="SPY,QQQ,COIN", help="Comma-separated")
    ap.add_argument("--limit", type=int, default=200)
    ap.add_argument("--out", default=None, help="Optional JSON path")
    args = ap.parse_args()

    # Load local envs if present (without overriding existing env)
    trading_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    load_simple_env_files([
        os.path.join(trading_dir, ".env"),
        os.path.expanduser("~/.openclaw/trading.env"),
    ])

    uw_key = (
        os.getenv("UNUSUAL_WHALES_API_KEY")
        or os.getenv("UNUSUALWHALES_API_KEY")
        or os.getenv("UNUSUAL_WHALES_KEY")
    )
    massive_key = os.getenv("MASSIVE_API_KEY")

    if not uw_key:
        raise SystemExit("Missing UNUSUAL_WHALES_API_KEY")

    uw = UnusualWhalesClient(api_key=uw_key)
    massive = MassiveClient(api_key=massive_key) if massive_key else None

    tickers = [t.strip().upper() for t in args.tickers.split(",") if t.strip()]

    rows: list[dict] = []
    for t in tickers:
        trades = uw.get_options_flow(t, limit=args.limit)

        price_change_pct = None
        if massive is not None:
            q = massive.get_stock_quote(t)
            if q and q.get("day"):
                c = _to_float(q["day"].get("c"), 0.0)
                o = _to_float(q["day"].get("o"), 0.0)
                price_change_pct = ((c - o) / o) * 100 if o else 0.0

        feats = extract_features(t, trades)
        sc = score(feats, price_change_pct=price_change_pct)

        rows.append({
            "features": asdict(feats),
            "score": sc,
        })

    out = {
        "ts": datetime.now().isoformat(),
        "tickers": tickers,
        "limit": args.limit,
        "rows": rows,
    }

    if args.out:
        os.makedirs(os.path.dirname(args.out), exist_ok=True)
        with open(args.out, "w") as f:
            json.dump(out, f, indent=2)
        print(f"Wrote: {args.out}")
    else:
        print(json.dumps(out, indent=2))

    try:
        uw.flush_metrics()
        if massive is not None:
            massive.flush_metrics()
    except Exception:
        pass


if __name__ == "__main__":
    main()
