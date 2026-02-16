"""Flow feature extraction + simple scoring for UnusualWhales whale trades.

Goal (toolstack-lab): turn raw UW flow alerts into a ranked list of *candidates*
we can inspect / backtest.

This is intentionally heuristic and best-effort: UW payload fields vary across
endpoints/versions.

No trading advice. Output is for research/triage only.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, asdict
from datetime import date, datetime
from typing import Any, Dict, Optional, Tuple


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
    if v is None:
        return default
    if isinstance(v, int):
        return v
    if isinstance(v, float):
        return int(v)
    try:
        return int(str(v).replace(",", "").strip())
    except (TypeError, ValueError):
        return default


def _parse_expiry(expiry: Any) -> Optional[date]:
    if not expiry:
        return None
    if isinstance(expiry, date) and not isinstance(expiry, datetime):
        return expiry
    s = str(expiry).strip()
    # common: "2026-03-20"
    for fmt in ("%Y-%m-%d", "%Y/%m/%d"):
        try:
            return datetime.strptime(s, fmt).date()
        except ValueError:
            pass
    return None


@dataclass
class WhaleTradeFeatures:
    ticker: str
    option_type: str  # CALL/PUT/UNKNOWN
    premium: float
    volume: int
    open_interest: int
    volume_oi_ratio: float
    has_sweep: bool
    all_opening_trades: Optional[bool]
    dte: Optional[int]
    iv_end: Optional[float]


def extract_features(trade: Dict[str, Any], *, today: Optional[date] = None) -> WhaleTradeFeatures:
    tkr = str(trade.get("ticker") or trade.get("ticker_symbol") or trade.get("symbol") or "").upper().strip()

    opt_type = str(trade.get("type") or trade.get("option_type") or "").upper().strip()
    if opt_type in ("C", "CALL", "CALLS"):
        opt_type = "CALL"
    elif opt_type in ("P", "PUT", "PUTS"):
        opt_type = "PUT"
    else:
        opt_type = "UNKNOWN"

    premium = _to_float(trade.get("total_premium", None))
    if premium == 0.0:
        premium = _to_float(trade.get("premium", 0.0))

    volume = _to_int(trade.get("volume", 0))
    oi = _to_int(trade.get("open_interest", 0))
    vor = _to_float(trade.get("volume_oi_ratio", 0.0))

    has_sweep = bool(trade.get("has_sweep", False))
    all_opening = trade.get("all_opening_trades", None)
    if isinstance(all_opening, str):
        all_opening = all_opening.lower() in ("true", "1", "yes")
    if not isinstance(all_opening, (bool, type(None))):
        all_opening = None

    iv_end = trade.get("iv_end", None)
    iv_end_f = _to_float(iv_end, default=0.0)
    iv_end_val = iv_end_f if iv_end is not None else None

    expiry = _parse_expiry(trade.get("expiry"))
    if today is None:
        today = date.today()
    dte = (expiry - today).days if expiry else None

    return WhaleTradeFeatures(
        ticker=tkr,
        option_type=opt_type,
        premium=premium,
        volume=volume,
        open_interest=oi,
        volume_oi_ratio=vor,
        has_sweep=has_sweep,
        all_opening_trades=all_opening,
        dte=dte,
        iv_end=iv_end_val,
    )


def score_trade(features: WhaleTradeFeatures) -> Tuple[float, Dict[str, float]]:
    """Return (score_0_100, component_breakdown).

    Heuristics (simple, explainable):
      - premium (log scaled)
      - volume/open-interest ratio (signals "unusual")
      - sweep flag
      - DTE preference (avoid 0DTE/1DTE noise; prefer ~7-45 days)
      - all_opening_trades (weak positive if true)

    This is deliberately not direction-aware; direction comes from option_type.
    """

    # Premium: 0..40
    # 10k => ~20, 100k => ~30, 1m => ~40
    prem = max(0.0, features.premium)
    prem_score = min(40.0, 10.0 * math.log10(1.0 + prem / 1000.0))  # /1k smooths tiny values

    # Vol/OI ratio: 0..25 (cap)
    vor = max(0.0, features.volume_oi_ratio)
    vor_score = min(25.0, vor * 5.0)  # ratio 5 => 25

    # Sweep: 0 or 10
    sweep_score = 10.0 if features.has_sweep else 0.0

    # DTE: 0..20
    dte_score = 0.0
    if features.dte is not None:
        if features.dte <= 1:
            dte_score = 2.0
        elif 2 <= features.dte <= 6:
            dte_score = 10.0
        elif 7 <= features.dte <= 45:
            dte_score = 20.0
        elif 46 <= features.dte <= 90:
            dte_score = 12.0
        else:
            dte_score = 6.0

    # Opening trades: 0..5
    opening_score = 5.0 if features.all_opening_trades is True else 0.0

    total = prem_score + vor_score + sweep_score + dte_score + opening_score
    total = max(0.0, min(100.0, total))

    return total, {
        "premium": prem_score,
        "volume_oi_ratio": vor_score,
        "sweep": sweep_score,
        "dte": dte_score,
        "opening": opening_score,
    }


def scored_candidate(trade: Dict[str, Any]) -> Dict[str, Any]:
    feats = extract_features(trade)
    score, components = score_trade(feats)

    # Keep a small slice of the original trade fields that are useful for review
    keep = {
        "id": trade.get("id"),
        "ticker": trade.get("ticker") or trade.get("ticker_symbol") or trade.get("symbol"),
        "type": trade.get("type") or trade.get("option_type"),
        "option_chain": trade.get("option_chain"),
        "expiry": trade.get("expiry"),
        "strike": trade.get("strike"),
        "underlying_price": trade.get("underlying_price"),
        "total_premium": trade.get("total_premium") or trade.get("premium"),
        "volume": trade.get("volume"),
        "open_interest": trade.get("open_interest"),
        "volume_oi_ratio": trade.get("volume_oi_ratio"),
        "has_sweep": trade.get("has_sweep"),
        "alert_rule": trade.get("alert_rule"),
        "created_at": trade.get("created_at"),
    }

    return {
        "score": score,
        "score_components": components,
        "features": asdict(feats),
        "trade": keep,
    }
