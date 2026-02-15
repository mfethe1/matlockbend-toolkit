"""UW flow → feature extraction → Massive greeks → simple trade-candidate scoring.

Goal: produce a small, *explainable* ranked list of contracts from UnusualWhales
flow alerts, enriched with Massive snapshot greeks/IV.

Design notes:
- We intentionally avoid any "magic" ML; scores are linear and debuggable.
- This is a prototype: it should run in <1 minute for a handful of tickers.
- Secrets must come from env (trading/.env or ~/.openclaw/trading.env).

Run:
  python3 trading/experiments/uw_massive_flow_scoring.py --tickers SPY,QQQ --limit 20

Outputs:
- trading/logs/flow_scoring_latest.json
"""

from __future__ import annotations

import argparse
import json
import math
import os
import tempfile
from dataclasses import dataclass
from datetime import datetime
from typing import Any, Dict, List, Optional, Tuple

# Local imports (allow running from repo root or trading/)
import sys

THIS_DIR = os.path.dirname(os.path.abspath(__file__))
TRADING_DIR = os.path.dirname(THIS_DIR)
sys.path.append(TRADING_DIR)

from massive_client import MassiveClient
from unusual_whales import UnusualWhalesClient
from utils.env import load_simple_env_files
from utils.lock import LockBusy, file_lock
from config import config


def _to_float(v: Any, default: float = 0.0) -> float:
    if v is None:
        return default
    if isinstance(v, (int, float)):
        return float(v)
    try:
        return float(str(v).replace(",", "").strip())
    except (TypeError, ValueError):
        return default


@dataclass
class FlowContract:
    ticker: str
    expiry: str
    strike: float
    option_type: str  # 'call'|'put'
    total_premium: float
    total_bid_side_prem: float
    total_ask_side_prem: float
    volume_oi_ratio: float
    trade_count: float
    has_sweep: bool
    all_opening_trades: bool
    raw: Dict[str, Any]


def parse_flow_trade(trade: Dict[str, Any]) -> Optional[FlowContract]:
    ticker = (trade.get("ticker") or trade.get("ticker_symbol") or "").upper().strip()
    expiry = str(trade.get("expiry") or trade.get("expiration") or "").strip()
    strike = _to_float(trade.get("strike"), default=0.0)

    opt_type = str(trade.get("type") or trade.get("option_type") or "").lower().strip()
    if opt_type not in {"call", "put"}:
        # Some payloads might include 'C'/'P'
        if opt_type in {"c", "call"}:
            opt_type = "call"
        elif opt_type in {"p", "put"}:
            opt_type = "put"

    if not ticker or not expiry or strike <= 0 or opt_type not in {"call", "put"}:
        return None

    return FlowContract(
        ticker=ticker,
        expiry=expiry,
        strike=strike,
        option_type=opt_type,
        total_premium=_to_float(trade.get("total_premium") or trade.get("premium"), default=0.0),
        total_bid_side_prem=_to_float(trade.get("total_bid_side_prem"), default=0.0),
        total_ask_side_prem=_to_float(trade.get("total_ask_side_prem"), default=0.0),
        volume_oi_ratio=_to_float(trade.get("volume_oi_ratio"), default=0.0),
        trade_count=_to_float(trade.get("trade_count"), default=0.0),
        has_sweep=bool(trade.get("has_sweep", False)),
        all_opening_trades=bool(trade.get("all_opening_trades", False)),
        raw=trade,
    )


def premium_score(total_premium: float) -> float:
    """0..1-ish. Uses log scaling; $10k -> ~0.5, $100k -> ~0.75, $1M -> ~1."""
    if total_premium <= 0:
        return 0.0
    return min(1.0, math.log10(total_premium) / 6.0)  # 10^6 => 1.0


def voi_score(volume_oi_ratio: float) -> float:
    """0..1-ish, soft cap."""
    if volume_oi_ratio <= 0:
        return 0.0
    return min(1.0, volume_oi_ratio / 10.0)


def sweep_score(has_sweep: bool) -> float:
    return 1.0 if has_sweep else 0.0


def opening_score(all_opening_trades: bool) -> float:
    return 1.0 if all_opening_trades else 0.0


def delta_score(delta: float) -> float:
    """Prefer mid-delta directional contracts: abs(delta) near 0.35-0.65."""
    d = abs(_to_float(delta))
    if d <= 0:
        return 0.0
    # triangular peak at 0.5, 0 at 0.1 and 0.9
    if d < 0.1 or d > 0.9:
        return 0.0
    return max(0.0, 1.0 - abs(d - 0.5) / 0.4)


def iv_score(iv: float) -> float:
    """Higher IV can matter (liquidity/interest). Normalize roughly."""
    v = _to_float(iv)
    if v <= 0:
        return 0.0
    # 20% -> 0.2, 80% -> 0.8; clamp
    return max(0.0, min(1.0, v))


def spread_score(spread_pct: float) -> float:
    """0..1 where 1 is tight spread. ~2% => good, 10% => bad."""
    s = _to_float(spread_pct)
    if s <= 0:
        return 0.5  # unknown; neutral
    if s <= 0.02:
        return 1.0
    if s >= 0.10:
        return 0.0
    # linear falloff between 2% and 10%
    return max(0.0, 1.0 - (s - 0.02) / 0.08)


def compute_score(*, c: FlowContract, greeks: Optional[Dict[str, Any]]) -> Tuple[float, Dict[str, float]]:
    parts: Dict[str, float] = {
        "premium": premium_score(c.total_premium),
        "voi": voi_score(c.volume_oi_ratio),
        "sweep": sweep_score(c.has_sweep),
        "opening": opening_score(c.all_opening_trades),
    }

    if greeks:
        parts["delta"] = delta_score(greeks.get("delta", 0.0))
        parts["iv"] = iv_score(greeks.get("implied_volatility", 0.0))
        parts["spread"] = spread_score(greeks.get("spread_pct", 0.0))
    else:
        parts["delta"] = 0.0
        parts["iv"] = 0.0
        parts["spread"] = 0.5

    # Weights tuned for "interesting flow" but with a small execution-quality penalty.
    weights = {
        "premium": 0.33,
        "voi": 0.20,
        "sweep": 0.15,
        "opening": 0.10,
        "delta": 0.15,
        "iv": 0.04,
        "spread": 0.03,
    }

    score = sum(parts[k] * weights[k] for k in weights)
    return score, parts


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--tickers", default="SPY,QQQ,COIN", help="comma-separated")
    parser.add_argument("--limit", type=int, default=25, help="UW flow alerts per ticker")
    parser.add_argument("--min_premium", type=float, default=25000.0, help="filter out tiny alerts")
    parser.add_argument(
        "--max_spread_pct",
        type=float,
        default=0.15,
        help="drop contracts with (ask-bid)/mid above this (requires Massive quote)",
    )
    parser.add_argument(
        "--out-json",
        default="",
        help="optional explicit JSON output path (default: trading/logs/flow_scoring_latest.json)",
    )
    parser.add_argument(
        "--out-md",
        default="",
        help="optional markdown summary output path",
    )
    parser.add_argument(
        "--top-n",
        type=int,
        default=15,
        help="how many rows to include in the markdown summary",
    )
    parser.add_argument(
        "--lock-file",
        default=os.path.join(TRADING_DIR, "logs", "locks", "uw_massive_flow_scoring.lock"),
        help="prevent overlapping runs",
    )
    args = parser.parse_args()

    # Load local envs if present (without overriding existing env).
    load_simple_env_files([
        os.path.join(TRADING_DIR, ".env"),
        os.path.expanduser("~/.openclaw/trading.env"),
    ])

    # Prefer env vars; fall back to validated config defaults (kept in trading/config.py).
    massive_key = os.getenv("MASSIVE_API_KEY") or config.massive_api_key
    uw_key = (
        os.getenv("UNUSUAL_WHALES_API_KEY")
        or os.getenv("UNUSUALWHALES_API_KEY")
        or os.getenv("UNUSUAL_WHALES_KEY")
        or config.unusual_whales_api_key
    )

    massive = MassiveClient(api_key=massive_key)
    uw = UnusualWhalesClient(api_key=uw_key)

    tickers = [t.strip().upper() for t in args.tickers.split(",") if t.strip()]

    ranked: List[Dict[str, Any]] = []

    try:
        with file_lock(args.lock_file):
            for t in tickers:
                flow = uw.get_options_flow(t, limit=args.limit)
                for tr in flow:
                    c = parse_flow_trade(tr)
                    if not c:
                        continue
                    if c.total_premium < args.min_premium:
                        continue

                    greeks = massive.get_greeks(c.ticker, c.strike, c.expiry, c.option_type)
                    if greeks and greeks.get("spread_pct", 0.0) and greeks["spread_pct"] > args.max_spread_pct:
                        continue

                    score, parts = compute_score(c=c, greeks=greeks)

                    ranked.append(
                        {
                            "ticker": c.ticker,
                            "expiry": c.expiry,
                            "strike": c.strike,
                            "option_type": c.option_type,
                            "total_premium": c.total_premium,
                            "volume_oi_ratio": c.volume_oi_ratio,
                            "trade_count": c.trade_count,
                            "has_sweep": c.has_sweep,
                            "all_opening_trades": c.all_opening_trades,
                            "greeks": greeks,
                            "score": score,
                            "score_parts": parts,
                            "raw": c.raw,
                        }
                    )

            ranked.sort(key=lambda x: x["score"], reverse=True)

            out = {
                "ts": datetime.now().isoformat(),
                "tickers": tickers,
                "limit": args.limit,
                "min_premium": args.min_premium,
                "top": ranked[:25],
                "count_considered": len(ranked),
            }

            out_path = args.out_json or os.path.join(TRADING_DIR, "logs", "flow_scoring_latest.json")
            os.makedirs(os.path.dirname(out_path), exist_ok=True)

            # Atomic write to avoid partial/corrupt JSON on interruption.
            fd, tmp_path = tempfile.mkstemp(
                prefix="flow_scoring_",
                suffix=".json",
                dir=os.path.dirname(out_path),
            )
            try:
                with os.fdopen(fd, "w") as f:
                    json.dump(out, f, indent=2, default=str)
                os.replace(tmp_path, out_path)
            finally:
                try:
                    if os.path.exists(tmp_path):
                        os.unlink(tmp_path)
                except Exception:
                    pass

    except LockBusy:
        print(f"Lock busy; another run is active: {args.lock_file}")
        return

    # flush metrics
    try:
        massive.flush_metrics()
        uw.flush_metrics()
    except Exception:
        pass

    if args.out_md:
        os.makedirs(os.path.dirname(args.out_md), exist_ok=True)
        top = ranked[: max(0, args.top_n)]
        lines: List[str] = []
        lines.append(f"# UW → Massive Flow Scoring")
        lines.append("")
        lines.append(f"- Generated: {out['ts']}")
        lines.append(f"- Tickers: {', '.join(tickers)}")
        lines.append(f"- UW limit/ticker: {args.limit}")
        lines.append(f"- Min premium: ${args.min_premium:,.0f}")
        lines.append(f"- Considered (post-filters): {len(ranked)}")
        lines.append(f"- JSON: `{out_path}`")
        lines.append("")

        if not top:
            lines.append("No contracts survived filters.")
        else:
            lines.append("## Top candidates")
            lines.append("")
            lines.append(
                "| Rank | Ticker | Expiry | Type | Strike | Premium | VOI | Δ | IV | Spread% | Score | Notes |"
            )
            lines.append(
                "|---:|---|---|---|---:|---:|---:|---:|---:|---:|---:|---|"
            )

            def fmt_pct(v: Any) -> str:
                x = _to_float(v, default=0.0)
                if x <= 0:
                    return ""
                # handle either 0.23 or 23
                if x > 1.5:
                    x = x / 100.0
                return f"{x * 100:.1f}%"

            def fmt_num(v: Any, nd: int = 2) -> str:
                x = _to_float(v, default=0.0)
                return f"{x:.{nd}f}" if x else ""

            for i, row in enumerate(top, start=1):
                g = row.get("greeks") or {}
                notes: List[str] = []
                if row.get("has_sweep"):
                    notes.append("sweep")
                if row.get("all_opening_trades"):
                    notes.append("opening")
                lines.append(
                    "| "
                    + " | ".join(
                        [
                            str(i),
                            str(row.get("ticker", "")),
                            str(row.get("expiry", "")),
                            str(row.get("option_type", ""))[:1].upper(),
                            fmt_num(row.get("strike"), 2),
                            f"${_to_float(row.get('total_premium'), 0.0):,.0f}",
                            fmt_num(row.get("volume_oi_ratio"), 2),
                            fmt_num(g.get("delta"), 2),
                            fmt_pct(g.get("implied_volatility")),
                            fmt_pct(g.get("spread_pct")),
                            fmt_num(row.get("score"), 3),
                            ",".join(notes),
                        ]
                    )
                    + " |"
                )

            lines.append("")
            lines.append("## How to reproduce")
            lines.append("")
            lines.append("```bash")
            lines.append(
                "python3 trading/experiments/uw_massive_flow_scoring.py "
                + f"--tickers {','.join(tickers)} --limit {args.limit} --min_premium {args.min_premium:g} "
                + f"--out-md {args.out_md!s}"
            )
            lines.append("```")

        with open(args.out_md, "w") as f:
            f.write("\n".join(lines).rstrip() + "\n")

    print(out_path)


if __name__ == "__main__":
    main()
