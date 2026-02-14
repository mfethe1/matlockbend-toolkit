#!/usr/bin/env python3
"""UW flow → feature extraction → trade-candidate scoring.

Goal: take a UW /option-trades/flow-alerts payload (cached JSON), extract a few
robust features, and output a ranked list of candidate underlyings.

Design constraints:
- Works offline on cached payloads (no API key required)
- Tolerates field drift (ticker vs ticker_symbol, numeric strings, missing fields)
- Produces explainable scores (component breakdown)

Usage:
  python3 trading/experiments/uw_flow_feature_scoring.py \
    --input /path/to/uw_flow_alerts_raw_latest.json \
    --outdir /path/to/output_dir

Outputs:
  - scored_trades.json  (per alert)
  - scored_tickers.json (aggregated per ticker)
"""

from __future__ import annotations

import argparse
import dataclasses
import datetime as dt
import json
import math
import os
from collections import defaultdict
from typing import Any, Dict, Iterable, List, Optional, Tuple


def _to_float(value: Any, default: float = 0.0) -> float:
    if value is None:
        return default
    if isinstance(value, (int, float)):
        return float(value)
    try:
        return float(str(value).replace(",", "").strip())
    except (TypeError, ValueError):
        return default


def _to_int(value: Any, default: int = 0) -> int:
    if value is None:
        return default
    if isinstance(value, int):
        return value
    if isinstance(value, float):
        return int(value)
    try:
        return int(float(str(value).replace(",", "").strip()))
    except (TypeError, ValueError):
        return default


def _upper(s: Any) -> str:
    return str(s or "").upper().strip()


@dataclasses.dataclass
class ParsedOcc:
    underlying: str
    exp: Optional[dt.date]
    cp: Optional[str]  # 'C' or 'P'
    strike: Optional[float]


def parse_occ_symbol(occ: str) -> ParsedOcc:
    """Parse an OCC-ish option symbol like SPY260216C00480000.

    UW uses a compact string in the `option_chain` field.

    Format (common):
      <root><YYMMDD><C|P><strike x 1000 padded to 8>

    Root length varies.
    """
    occ = str(occ or "").strip().upper()
    # Need at least 6(date)+1(cp)+8(strike)=15 chars after root.
    if len(occ) < 15:
        return ParsedOcc(underlying=occ, exp=None, cp=None, strike=None)

    tail = occ[-15:]
    root = occ[:-15]

    yymmdd = tail[:6]
    cp = tail[6:7]
    strike_raw = tail[7:]

    exp = None
    try:
        yy = int(yymmdd[:2])
        mm = int(yymmdd[2:4])
        dd = int(yymmdd[4:6])
        # Assume 20xx for 00-79, 19xx for 80-99 (standard-ish).
        year = 2000 + yy if yy < 80 else 1900 + yy
        exp = dt.date(year, mm, dd)
    except Exception:
        exp = None

    strike = None
    try:
        strike = int(strike_raw) / 1000.0
    except Exception:
        strike = None

    if cp not in ("C", "P"):
        cp = None

    return ParsedOcc(underlying=root, exp=exp, cp=cp, strike=strike)


def _sigmoid(x: float) -> float:
    # Numerically stable-ish sigmoid
    if x >= 0:
        z = math.exp(-x)
        return 1.0 / (1.0 + z)
    z = math.exp(x)
    return z / (1.0 + z)


def score_alert(alert: Dict[str, Any], *, today: dt.date) -> Dict[str, Any]:
    """Return normalized features + an explainable score for a single alert."""

    ticker = _upper(alert.get("ticker") or alert.get("ticker_symbol") or alert.get("symbol"))
    opt = parse_occ_symbol(alert.get("option_chain") or "")

    total_prem = _to_float(alert.get("total_premium") or alert.get("premium"))
    ask_prem = _to_float(alert.get("total_ask_side_prem"))
    bid_prem = _to_float(alert.get("total_bid_side_prem"))

    # If ask/bid missing but total_prem exists, leave at 0.
    side_ratio = 0.0
    if (ask_prem + bid_prem) > 0:
        side_ratio = (ask_prem - bid_prem) / (ask_prem + bid_prem)  # -1..+1

    volume = _to_int(alert.get("volume") or alert.get("total_size"))
    oi = _to_int(alert.get("open_interest"))
    voi = _to_float(alert.get("volume_oi_ratio"))
    if voi == 0.0 and oi > 0:
        voi = volume / float(oi)

    trade_count = _to_int(alert.get("trade_count"))

    has_sweep = bool(alert.get("has_sweep"))
    has_multileg = bool(alert.get("has_multileg"))
    all_opening = bool(alert.get("all_opening_trades"))

    # DTE: penalize super-far and super-close a bit; prefer 7-45.
    dte = None
    if opt.exp:
        dte = (opt.exp - today).days

    # Feature transforms (0..1-ish)
    prem_score = _sigmoid((math.log10(total_prem + 1) - 4.5) * 1.2)  # ~50k pivot
    voi_score = _sigmoid((math.log10(voi + 1e-9) - 0.0) * 1.5)  # pivot around 1x
    tc_score = _sigmoid((math.log10(trade_count + 1) - 0.7) * 2.0)  # pivot ~5

    sweep_bonus = 0.10 if has_sweep else 0.0
    opening_bonus = 0.08 if all_opening else 0.0
    multileg_penalty = -0.05 if has_multileg else 0.0

    # DTE shaping: prefer 7-45d; neutral outside, slight penalty if <=2d or >120d.
    dte_adj = 0.0
    if dte is not None:
        if dte <= 2:
            dte_adj = -0.08
        elif 7 <= dte <= 45:
            dte_adj = 0.06
        elif dte > 120:
            dte_adj = -0.04

    # Direction proxy:
    # - side_ratio>0 means more ask-side premium (likely buyers)
    # - for calls, ask-side -> bullish; for puts, ask-side -> bearish (bearish underlying)
    cp = opt.cp
    direction = "UNKNOWN"
    dir_score = 0.0
    if cp in ("C", "P") and (ask_prem + bid_prem) > 0:
        if cp == "C":
            dir_score = side_ratio  # -1..1
            direction = "BULLISH" if side_ratio > 0.2 else "BEARISH" if side_ratio < -0.2 else "MIXED"
        else:  # put
            dir_score = -side_ratio
            direction = "BEARISH" if side_ratio > 0.2 else "BULLISH" if side_ratio < -0.2 else "MIXED"

    # Base score: premium + VOI + trade count, plus small structure adjustments.
    base = (
        0.45 * prem_score
        + 0.35 * voi_score
        + 0.20 * tc_score
        + sweep_bonus
        + opening_bonus
        + multileg_penalty
        + dte_adj
    )

    # Final: nudge by direction confidence magnitude (small effect)
    final = max(0.0, min(1.0, base + 0.06 * abs(dir_score)))

    return {
        "ticker": ticker or opt.underlying,
        "occ": alert.get("option_chain"),
        "underlying": opt.underlying,
        "exp": opt.exp.isoformat() if opt.exp else None,
        "dte": dte,
        "cp": cp,
        "strike": opt.strike,
        "total_premium": total_prem,
        "ask_premium": ask_prem,
        "bid_premium": bid_prem,
        "side_ratio": side_ratio,
        "direction": direction,
        "volume": volume,
        "open_interest": oi,
        "volume_oi_ratio": voi,
        "trade_count": trade_count,
        "has_sweep": has_sweep,
        "has_multileg": has_multileg,
        "all_opening_trades": all_opening,
        "scores": {
            "premium": prem_score,
            "voi": voi_score,
            "trade_count": tc_score,
            "dte_adj": dte_adj,
            "sweep_bonus": sweep_bonus,
            "opening_bonus": opening_bonus,
            "multileg_penalty": multileg_penalty,
            "dir_conf": abs(dir_score),
        },
        "score": final,
    }


def aggregate_by_ticker(scored: Iterable[Dict[str, Any]]) -> List[Dict[str, Any]]:
    by = defaultdict(list)
    for row in scored:
        t = row.get("ticker") or ""
        if not t:
            continue
        by[t].append(row)

    out: List[Dict[str, Any]] = []
    for t, rows in by.items():
        rows_sorted = sorted(rows, key=lambda r: float(r.get("score", 0.0)), reverse=True)
        top = rows_sorted[0]
        total_prem = sum(float(r.get("total_premium", 0.0) or 0.0) for r in rows)
        avg_score = sum(float(r.get("score", 0.0) or 0.0) for r in rows) / max(1, len(rows))

        bulls = sum(1 for r in rows if r.get("direction") == "BULLISH")
        bears = sum(1 for r in rows if r.get("direction") == "BEARISH")
        mixed = len(rows) - bulls - bears

        out.append(
            {
                "ticker": t,
                "n_alerts": len(rows),
                "total_premium": total_prem,
                "avg_score": avg_score,
                "direction_counts": {"BULLISH": bulls, "BEARISH": bears, "MIXED_OR_UNKNOWN": mixed},
                "top_alert": {
                    "occ": top.get("occ"),
                    "score": top.get("score"),
                    "direction": top.get("direction"),
                    "exp": top.get("exp"),
                    "dte": top.get("dte"),
                    "cp": top.get("cp"),
                    "strike": top.get("strike"),
                    "total_premium": top.get("total_premium"),
                    "volume_oi_ratio": top.get("volume_oi_ratio"),
                    "trade_count": top.get("trade_count"),
                    "has_sweep": top.get("has_sweep"),
                },
            }
        )

    out.sort(key=lambda r: (r["avg_score"], r["total_premium"], r["n_alerts"]), reverse=True)
    return out


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--input", required=True)
    ap.add_argument("--outdir", required=True)
    ap.add_argument("--today", default=None, help="Override today YYYY-MM-DD")
    args = ap.parse_args()

    today = dt.date.today() if not args.today else dt.date.fromisoformat(args.today)

    with open(args.input, "r") as f:
        payload = json.load(f)

    alerts = payload.get("data") if isinstance(payload, dict) else payload
    if not isinstance(alerts, list):
        raise SystemExit("Unexpected input format: expected list or dict with `data`.")

    scored = [score_alert(a, today=today) for a in alerts]
    tickers = aggregate_by_ticker(scored)

    os.makedirs(args.outdir, exist_ok=True)
    with open(os.path.join(args.outdir, "scored_trades.json"), "w") as f:
        json.dump(scored, f, indent=2, sort_keys=True)
    with open(os.path.join(args.outdir, "scored_tickers.json"), "w") as f:
        json.dump(tickers, f, indent=2, sort_keys=True)

    # Emit a tiny console summary for quick checks
    print(f"today={today.isoformat()} alerts={len(scored)} tickers={len(tickers)}")
    print("top10:")
    for row in tickers[:10]:
        print(
            f"  {row['ticker']:<6} avg_score={row['avg_score']:.3f} total_prem=${row['total_premium']:.0f} n={row['n_alerts']}"
        )

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
