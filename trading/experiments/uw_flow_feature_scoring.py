"""UW flow -> feature extraction -> candidate scoring (v0)

Goal: turn UnusualWhales *aggregated* flow alerts into an explainable ranking that can be
piped into later strike-selection / execution layers.

This script is intentionally dependency-light (stdlib only).

Input format expected:
- A dict keyed by ticker, where each value is {data:[...], newer_than:..., older_than:...}
  (matches the stored artifacts: uw_flow_alerts_raw_latest.json)

Output:
- JSON list of scored candidates (flat, across tickers)

Usage:
  python3 trading/experiments/uw_flow_feature_scoring.py \
    --input /Volumes/EDrive-1/Projects/agent-coordination/uw_flow_alerts_raw_latest.json \
    --out /tmp/uw_scored.json --top 50
"""

from __future__ import annotations

import argparse
import json
import math
from dataclasses import dataclass, asdict
from datetime import datetime, date
from typing import Any, Dict, List, Optional, Tuple


def _parse_date(s: str) -> Optional[date]:
    if not s:
        return None
    for fmt in ("%Y-%m-%d", "%Y-%m-%dT%H:%M:%S", "%Y-%m-%dT%H:%M:%S.%f"):
        try:
            return datetime.strptime(s, fmt).date()
        except Exception:
            continue
    return None


def _safe_float(x: Any, default: float = 0.0) -> float:
    try:
        if x is None:
            return default
        return float(x)
    except Exception:
        return default


def _spread_pct(bid: float, ask: float, mid: float) -> float:
    if bid <= 0 or ask <= 0 or mid <= 0:
        return 1.0
    return max(0.0, min(1.0, (ask - bid) / mid))


@dataclass
class ScoredCandidate:
    ticker: str
    option_type: str  # call|put|unknown
    expiry: str
    dte: Optional[int]
    strike: float
    underlying_price: float

    total_premium: float
    total_size: float
    volume: float
    open_interest: float
    volume_oi_ratio: float

    bid: float
    ask: float
    price: float
    spread_pct: float

    has_sweep: bool
    all_opening_trades: bool
    has_singleleg: bool
    has_multileg: bool

    score: float
    score_components: Dict[str, float]
    source_id: Optional[str] = None


def score_alert(alert: Dict[str, Any]) -> Tuple[float, Dict[str, float]]:
    """Explainable heuristic score.

    Notes:
    - This is NOT a trading signal by itself.
    - It’s designed to surface “interesting + tradable” candidates for deeper filtering.
    """

    total_premium = _safe_float(alert.get("total_premium"))
    volume_oi_ratio = _safe_float(alert.get("volume_oi_ratio"))
    bid = _safe_float(alert.get("bid"))
    ask = _safe_float(alert.get("ask"))
    price = _safe_float(alert.get("price"))

    mid = price if price > 0 else ((bid + ask) / 2.0 if bid and ask else 0.0)
    spread = _spread_pct(bid, ask, mid)

    # Premium: log-scale so $10k vs $100k isn’t a 10x score blowout
    prem = math.log10(total_premium + 1.0)  # 0..~6

    # Opening is meaningful (new positioning), but not always available / reliable.
    opening = 1.0 if bool(alert.get("all_opening_trades")) else 0.0

    # Sweeps can indicate urgency.
    sweep = 1.0 if bool(alert.get("has_sweep")) else 0.0

    # Volume/OI: cap to avoid extreme artifacts
    voi = min(volume_oi_ratio, 5.0) / 5.0  # 0..1

    # Liquidity / tradability penalty
    liq_penalty = min(spread, 0.25) / 0.25  # 0..1 (1 = bad)

    # DTE preference: we generally prefer 7-45 DTE for “actionable” swing positioning.
    dte = None
    expiry = _parse_date(str(alert.get("expiry") or ""))
    if expiry:
        dte = (expiry - date.today()).days

    if dte is None:
        dte_bonus = 0.0
    elif 7 <= dte <= 45:
        dte_bonus = 1.0
    elif 1 <= dte < 7:
        dte_bonus = 0.3
    elif 45 < dte <= 90:
        dte_bonus = 0.5
    else:
        dte_bonus = 0.1

    # Combine. Keep it bounded and interpretable.
    components = {
        "prem_log10": prem,
        "opening": opening,
        "sweep": sweep,
        "voi": voi,
        "dte_bonus": dte_bonus,
        "liq_penalty": liq_penalty,
    }

    score = (
        (1.8 * prem)
        + (0.8 * opening)
        + (0.6 * sweep)
        + (0.8 * voi)
        + (0.6 * dte_bonus)
        - (1.2 * liq_penalty)
    )

    return score, components


def infer_option_type(alert: Dict[str, Any]) -> str:
    raw = (alert.get("type") or "").lower().strip()
    if raw in {"call", "put"}:
        return raw
    return "unknown"


def flatten_alerts(payload: Dict[str, Any]) -> List[Dict[str, Any]]:
    out: List[Dict[str, Any]] = []
    for ticker, bundle in payload.items():
        if not isinstance(bundle, dict):
            continue
        data = bundle.get("data")
        if not isinstance(data, list):
            continue
        for item in data:
            if isinstance(item, dict):
                if "ticker" not in item:
                    item = {**item, "ticker": ticker}
                out.append(item)
    return out


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--input", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--top", type=int, default=50)
    args = ap.parse_args()

    with open(args.input, "r") as f:
        payload = json.load(f)

    alerts = flatten_alerts(payload)
    scored: List[ScoredCandidate] = []

    for a in alerts:
        score, comps = score_alert(a)
        opt_type = infer_option_type(a)
        expiry_str = str(a.get("expiry") or "")
        expiry_dt = _parse_date(expiry_str)
        dte = (expiry_dt - date.today()).days if expiry_dt else None

        bid = _safe_float(a.get("bid"))
        ask = _safe_float(a.get("ask"))
        price = _safe_float(a.get("price"))
        mid = price if price > 0 else ((bid + ask) / 2.0 if bid and ask else 0.0)

        c = ScoredCandidate(
            ticker=str(a.get("ticker") or ""),
            option_type=opt_type,
            expiry=expiry_str,
            dte=dte,
            strike=_safe_float(a.get("strike")),
            underlying_price=_safe_float(a.get("underlying_price")),
            total_premium=_safe_float(a.get("total_premium")),
            total_size=_safe_float(a.get("total_size")),
            volume=_safe_float(a.get("volume")),
            open_interest=_safe_float(a.get("open_interest")),
            volume_oi_ratio=_safe_float(a.get("volume_oi_ratio")),
            bid=bid,
            ask=ask,
            price=price,
            spread_pct=_spread_pct(bid, ask, mid),
            has_sweep=bool(a.get("has_sweep")),
            all_opening_trades=bool(a.get("all_opening_trades")),
            has_singleleg=bool(a.get("has_singleleg")),
            has_multileg=bool(a.get("has_multileg")),
            score=score,
            score_components=comps,
            source_id=str(a.get("id")) if a.get("id") is not None else None,
        )
        scored.append(c)

    scored.sort(key=lambda x: x.score, reverse=True)
    top = scored[: max(1, args.top)]

    with open(args.out, "w") as f:
        json.dump([asdict(x) for x in top], f, indent=2, sort_keys=True)

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
