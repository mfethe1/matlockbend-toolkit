"""UW Flow -> feature extraction -> trade-candidate scoring (heuristic).

Goal
----
Turn raw UnusualWhales flow alerts into a ranked list of *candidates* per ticker.
This is intentionally lightweight + explainable (not ML).

Outputs
-------
- JSON: trading/logs/uw_flow_candidates_latest.json

Usage
-----
From repo root:
  python -m trading.experiments.uw_flow_candidate_scoring --tickers SPY,QQQ,COIN --limit 200

Or from trading/ dir:
  python experiments/uw_flow_candidate_scoring.py --tickers SPY,QQQ --limit 200

Notes
-----
- Requires UNUSUAL_WHALES_API_KEY in env (or ~/.openclaw/trading.env).
- No trading/execution. This is signal generation only.
"""

from __future__ import annotations

import argparse
import json
import math
import os
import tempfile
from dataclasses import asdict, dataclass
from datetime import datetime, date
from typing import Any, Dict, List, Optional, Tuple

try:
    import fcntl  # type: ignore
except Exception:  # pragma: no cover
    fcntl = None  # type: ignore

# Allow local imports when run as a script within trading/
if __package__ is None or __package__ == "":
    import sys

    sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

try:
    # When executed as a module: python -m trading.experiments....
    from trading.unusual_whales import UnusualWhalesClient  # type: ignore
    from trading.utils.env import load_simple_env_files  # type: ignore
    from trading.utils.logger import setup_logger  # type: ignore
except ImportError:  # pragma: no cover
    # When executed from within trading/: python experiments/...
    from unusual_whales import UnusualWhalesClient  # type: ignore
    from utils.env import load_simple_env_files  # type: ignore
    from utils.logger import setup_logger  # type: ignore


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
    try:
        return int(float(value))
    except Exception:
        return default


def _parse_date(value: Any) -> Optional[date]:
    if not value:
        return None
    s = str(value).strip()
    # Common formats seen: 2026-02-21, 02/21/2026
    for fmt in ("%Y-%m-%d", "%m/%d/%Y", "%Y/%m/%d"):
        try:
            return datetime.strptime(s, fmt).date()
        except ValueError:
            pass
    return None


def _dte(exp: Optional[date], now: date) -> Optional[int]:
    if not exp:
        return None
    return (exp - now).days


def _acquire_lock(lock_path: str):
    """Best-effort lock to prevent overlapping runs on shared outputs."""

    if fcntl is None:
        return None

    os.makedirs(os.path.dirname(lock_path), exist_ok=True)
    lock_f = open(lock_path, "w")
    fcntl.flock(lock_f, fcntl.LOCK_EX)
    return lock_f


def _atomic_write_json(path: str, data: Any) -> None:
    os.makedirs(os.path.dirname(path), exist_ok=True)
    fd, tmp = tempfile.mkstemp(prefix=".tmp_", suffix=".json", dir=os.path.dirname(path))
    try:
        with os.fdopen(fd, "w") as f:
            json.dump(data, f, indent=2)
        os.replace(tmp, path)
    finally:
        try:
            if os.path.exists(tmp):
                os.unlink(tmp)
        except Exception:
            pass


@dataclass
class FlowCandidate:
    ticker: str
    direction: str  # BULLISH|BEARISH|UNKNOWN
    score: float

    # Core features (best-effort)
    option_type: str  # CALL|PUT|UNKNOWN
    strike: float
    expiration: Optional[str]
    dte: Optional[int]

    total_premium: float
    volume: int

    # Metadata for debugging
    is_sweep: Optional[bool]
    raw_id: Optional[str]
    raw: Dict[str, Any]


def _infer_direction(trade: Dict[str, Any]) -> str:
    """Infer bullish/bearish from (ask vs bid) and option type.

    If buying at ask: calls = bullish, puts = bearish.
    If selling at bid: calls = bearish, puts = bullish.
    Fallback to sentiment field when present.
    """

    option_type = str(trade.get("type") or trade.get("option_type") or "").upper()
    option_type = option_type if option_type in {"CALL", "PUT"} else "UNKNOWN"

    ask_prem = _to_float(trade.get("total_ask_side_prem"), 0.0)
    bid_prem = _to_float(trade.get("total_bid_side_prem"), 0.0)

    if ask_prem or bid_prem:
        if ask_prem > bid_prem:
            # buy at ask
            if option_type == "CALL":
                return "BULLISH"
            if option_type == "PUT":
                return "BEARISH"
        elif bid_prem > ask_prem:
            # sell at bid
            if option_type == "CALL":
                return "BEARISH"
            if option_type == "PUT":
                return "BULLISH"

    sentiment = str(trade.get("sentiment") or "").upper()
    if sentiment in {"BULLISH", "BEARISH"}:
        return sentiment

    return "UNKNOWN"


def _score_trade(trade: Dict[str, Any], *, now: date) -> Tuple[float, Dict[str, Any]]:
    """Heuristic scoring; returns (score, debug)."""

    total_premium = _to_float(trade.get("total_premium"), 0.0)
    if total_premium == 0.0:
        total_premium = _to_float(trade.get("premium"), 0.0)

    volume = _to_int(trade.get("volume"), 0)

    exp = (
        trade.get("expiration")
        or trade.get("expiry")
        or trade.get("exp")
        or trade.get("date")
    )
    exp_d = _parse_date(exp)
    dte = _dte(exp_d, now)

    option_type = str(trade.get("type") or trade.get("option_type") or "").upper()
    if option_type not in {"CALL", "PUT"}:
        option_type = "UNKNOWN"

    direction = _infer_direction(trade)

    # Sweep flag appears under a few names
    sweep_raw = trade.get("is_sweep")
    if sweep_raw is None:
        sweep_raw = trade.get("sweep")
    is_sweep = None
    if sweep_raw is not None:
        is_sweep = bool(sweep_raw)

    # Core weighting: premium magnitude (log scale)
    premium_component = math.log1p(max(total_premium, 0.0))

    # Volume matters, but less than premium
    volume_component = math.log1p(max(volume, 0))

    # DTE shaping: prefer 7-45; penalize very short (0-2) and very long (>90)
    dte_component = 0.0
    if dte is not None:
        if dte < 0:
            dte_component = -2.0
        elif dte <= 2:
            dte_component = -1.0
        elif 3 <= dte <= 7:
            dte_component = 0.5
        elif 8 <= dte <= 45:
            dte_component = 1.0
        elif 46 <= dte <= 90:
            dte_component = 0.3
        else:
            dte_component = -0.3

    # Direction confidence: if we could infer (not UNKNOWN), boost
    direction_component = 0.7 if direction != "UNKNOWN" else 0.0

    # Sweep boost (often indicates urgency)
    sweep_component = 0.5 if is_sweep else 0.0

    # Combine: keep scores in a ~0-20 range
    score = (
        0.9 * premium_component
        + 0.4 * volume_component
        + dte_component
        + direction_component
        + sweep_component
    )

    debug = {
        "total_premium": total_premium,
        "volume": volume,
        "dte": dte,
        "direction": direction,
        "is_sweep": is_sweep,
        "premium_component": premium_component,
        "volume_component": volume_component,
        "dte_component": dte_component,
        "direction_component": direction_component,
        "sweep_component": sweep_component,
    }
    return float(score), debug


def rank_flow_candidates(
    *,
    uw: UnusualWhalesClient,
    tickers: List[str],
    limit: int,
    top_n_per_ticker: int,
) -> Dict[str, Any]:
    logger = setup_logger(name="uw_flow_candidate_scoring")

    now_dt = datetime.now()
    now = now_dt.date()

    results: Dict[str, Any] = {
        "ts": now_dt.isoformat(),
        "tickers": {},
    }

    for ticker in tickers:
        t = ticker.strip().upper()
        if not t:
            continue

        flow = uw.get_options_flow(t, limit=limit)
        candidates: List[FlowCandidate] = []

        for trade in flow:
            score, _debug = _score_trade(trade, now=now)

            option_type = str(trade.get("type") or trade.get("option_type") or "").upper()
            if option_type not in {"CALL", "PUT"}:
                option_type = "UNKNOWN"

            strike = _to_float(trade.get("strike"), 0.0)
            expiration = (
                trade.get("expiration")
                or trade.get("expiry")
                or trade.get("exp")
                or trade.get("date")
            )
            exp_d = _parse_date(expiration)
            dte = _dte(exp_d, now)

            total_premium = _to_float(trade.get("total_premium"), 0.0)
            if total_premium == 0.0:
                total_premium = _to_float(trade.get("premium"), 0.0)

            is_sweep = trade.get("is_sweep")
            if is_sweep is None:
                is_sweep = trade.get("sweep")
            is_sweep_bool = None if is_sweep is None else bool(is_sweep)

            raw_id = None
            for k in ("id", "_id", "trade_id", "alert_id"):
                if trade.get(k):
                    raw_id = str(trade.get(k))
                    break

            direction = _infer_direction(trade)

            candidates.append(
                FlowCandidate(
                    ticker=t,
                    direction=direction,
                    score=score,
                    option_type=option_type,
                    strike=strike,
                    expiration=str(expiration) if expiration is not None else None,
                    dte=dte,
                    total_premium=total_premium,
                    volume=_to_int(trade.get("volume"), 0),
                    is_sweep=is_sweep_bool,
                    raw_id=raw_id,
                    raw=trade,
                )
            )

        candidates.sort(key=lambda c: c.score, reverse=True)
        top = candidates[:top_n_per_ticker]

        logger.info(f"{t}: {len(flow)} trades -> top {len(top)} candidates")

        results["tickers"][t] = {
            "count": len(flow),
            "top": [asdict(c) for c in top],
        }

    return results


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--tickers",
        default="SPY,QQQ,COIN,ORCL,XOM",
        help="Comma-separated list of tickers",
    )
    parser.add_argument("--limit", type=int, default=200)
    parser.add_argument("--top", type=int, default=10, help="Top N candidates per ticker")
    args = parser.parse_args()

    # Load local envs if present (without overriding existing env).
    base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    load_simple_env_files(
        [
            os.path.join(base_dir, ".env"),
            os.path.expanduser("~/.openclaw/trading.env"),
        ]
    )

    uw_key = (
        os.getenv("UNUSUAL_WHALES_API_KEY")
        or os.getenv("UNUSUALWHALES_API_KEY")
        or os.getenv("UNUSUAL_WHALES_KEY")
    )
    if not uw_key:
        raise SystemExit(
            "Missing UNUSUAL_WHALES_API_KEY (or UNUSUALWHALES_API_KEY) in env; "
            "set it in trading/.env or ~/.openclaw/trading.env"
        )

    uw = UnusualWhalesClient(api_key=uw_key)

    tickers = [t.strip().upper() for t in str(args.tickers).split(",") if t.strip()]
    out_path = os.path.join(base_dir, "logs", "uw_flow_candidates_latest.json")
    lock_f = _acquire_lock(os.path.join(base_dir, "logs", "locks", "uw_flow_candidate_scoring.lock"))
    try:
        results = rank_flow_candidates(
            uw=uw, tickers=tickers, limit=args.limit, top_n_per_ticker=args.top
        )
        _atomic_write_json(out_path, results)
    finally:
        try:
            if lock_f is not None:
                lock_f.close()
        except Exception:
            pass

    print(out_path)


if __name__ == "__main__":
    main()
