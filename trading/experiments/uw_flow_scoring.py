"""UW flow → feature extraction → trade-candidate scoring.

Weekend toolstack lab experiment (hourly pressure test).

What it does:
- Pulls recent UnusualWhales flow alerts (whale trades) across the market.
- Aggregates by ticker and computes:
  - trade_count
  - total_abs_premium
  - call_vs_put_share (best-effort)
  - flow_sentiment + confirmation_score (existing client methods)
- (Optional) For top tickers, uses Massive to pick a representative ~0.30 delta contract
  to demonstrate UW→Massive handoff.

Outputs JSON to trading/logs/uw_flow_scoring_latest.json

Usage:
  python trading/experiments/uw_flow_scoring.py

Env vars (or trading/.env or ~/.openclaw/trading.env):
  UNUSUAL_WHALES_API_KEY
  MASSIVE_API_KEY (optional for delta selection)

Notes:
- This script intentionally supports offline sample mode so the pipeline can be
  validated even when API keys are missing.
"""

from __future__ import annotations

import fcntl
import json
import os
import sys
import tempfile
from dataclasses import dataclass
from datetime import datetime, timedelta

# Allow imports when running from repo root
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))  # trading/

from unusual_whales import UnusualWhalesClient
from utils.env import load_simple_env_files

try:
    from massive_client import MassiveClient
except Exception:  # pragma: no cover
    MassiveClient = None  # type: ignore

# Load local envs if present (without overriding existing env).
_base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))  # trading/
load_simple_env_files([
    os.path.join(_base_dir, ".env"),
    os.path.expanduser("~/.openclaw/trading.env"),
])


def _to_float(v, default: float = 0.0) -> float:
    if v is None:
        return default
    if isinstance(v, (int, float)):
        return float(v)
    try:
        return float(str(v).replace(",", "").strip())
    except Exception:
        return default


def _ticker_from_trade(trade: dict) -> str:
    t = trade.get("ticker") or trade.get("ticker_symbol") or trade.get("symbol") or ""
    return str(t).upper().strip()


def _option_type_from_trade(trade: dict) -> str:
    # v3 tends to use `type` (CALL/PUT). Legacy: option_type.
    ot = trade.get("type") or trade.get("option_type") or ""
    return str(ot).upper().strip()


def _premium_from_trade(trade: dict) -> float:
    prem = _to_float(trade.get("total_premium", None))
    if prem == 0.0:
        prem = _to_float(trade.get("premium", 0.0))
    return prem


@dataclass
class TickerAgg:
    ticker: str
    trade_count: int = 0
    total_abs_premium: float = 0.0
    call_count: int = 0
    put_count: int = 0


def _atomic_write_json(path: str, payload: dict) -> None:
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp_fd, tmp_path = tempfile.mkstemp(prefix="uw_flow_scoring_", suffix=".json", dir=os.path.dirname(path))
    try:
        with os.fdopen(tmp_fd, "w") as f:
            json.dump(payload, f, indent=2)
        os.replace(tmp_path, path)
    finally:
        try:
            if os.path.exists(tmp_path):
                os.unlink(tmp_path)
        except Exception:
            pass


def run(limit: int = 250, top_n: int = 12, delta_pick_n: int = 3, *, offline_ok: bool = True) -> dict:
    """Run the scoring pipeline.

    Includes a lockfile so this experiment can't overlap with itself (e.g., when
    kicked off by multiple cron jobs).
    """

    trading_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    lock_dir = os.path.join(trading_dir, "logs", "locks")
    os.makedirs(lock_dir, exist_ok=True)
    lock_path = os.path.join(lock_dir, "uw_flow_scoring.lock")

    uw_key = (
        os.getenv("UNUSUAL_WHALES_API_KEY")
        or os.getenv("UNUSUALWHALES_API_KEY")
        or os.getenv("UNUSUAL_WHALES_KEY")
    )

    lock_f = open(lock_path, "w")
    try:
        fcntl.flock(lock_f.fileno(), fcntl.LOCK_EX)

        # 1) Pull market-wide whale-ish trades.
        # Note: UnusualWhalesClient.get_whale_trades uses /flow-alerts with min_premium filter.
        # We keep it modest to stay under rate limits and finish <55m.
        uw = None
        if uw_key:
            uw = UnusualWhalesClient(api_key=uw_key)
            trades = uw.get_whale_trades(min_premium=100_000)
            trades = (trades or [])[:limit]
            source = {"mode": "live", "min_premium": 100_000, "limit": limit}
        else:
            if not offline_ok:
                return {"error": "missing UNUSUAL_WHALES_API_KEY"}
            # Offline prototyping mode: lets us validate scoring + artifacts even when keys aren't present.
            trades = [
                {"ticker_symbol": "SPY", "type": "CALL", "total_premium": 215000, "volume": 1200},
                {"ticker_symbol": "SPY", "type": "PUT", "total_premium": 132000, "volume": 900},
                {"ticker_symbol": "COIN", "type": "PUT", "total_premium": 510000, "volume": 400},
                {"ticker_symbol": "COIN", "type": "PUT", "total_premium": 260000, "volume": 210},
                {"ticker_symbol": "NVDA", "type": "CALL", "total_premium": 420000, "volume": 320},
                {"ticker_symbol": "NVDA", "type": "CALL", "total_premium": 180000, "volume": 140},
                {"ticker_symbol": "TSLA", "type": "PUT", "total_premium": 155000, "volume": 150},
            ]
            source = {"mode": "offline_sample", "note": "No UNUSUAL_WHALES_API_KEY found; using embedded sample trades"}

        aggs: dict[str, TickerAgg] = {}
        for tr in trades:
            ticker = _ticker_from_trade(tr)
            if not ticker:
                continue
            a = aggs.get(ticker)
            if not a:
                a = TickerAgg(ticker=ticker)
                aggs[ticker] = a

            a.trade_count += 1
            a.total_abs_premium += abs(_premium_from_trade(tr))

            ot = _option_type_from_trade(tr)
            if ot == "CALL":
                a.call_count += 1
            elif ot == "PUT":
                a.put_count += 1

        ranked = sorted(
            aggs.values(),
            key=lambda x: (x.trade_count, x.total_abs_premium),
            reverse=True,
        )[:top_n]

        # 2) Enrich: per-ticker sentiment + confirmation score (existing methods).
        enriched = []
        for a in ranked:
            if uw is not None:
                sent = uw.analyze_flow_sentiment(a.ticker)
                conf = uw.get_confirmation_score(a.ticker)
            else:
                # Basic fallback sentiment based on call/put counts in the sample.
                total = a.call_count + a.put_count
                if total == 0:
                    s = "NEUTRAL"
                    c = 0.0
                else:
                    call_ratio = a.call_count / total
                    if call_ratio > 0.6:
                        s = "BULLISH"
                        c = call_ratio
                    elif call_ratio < 0.4:
                        s = "BEARISH"
                        c = 1.0 - call_ratio
                    else:
                        s = "NEUTRAL"
                        c = 0.5
                sent = {"ticker": a.ticker, "sentiment": s, "confidence": c, "offline": True}
                conf = round(c * 100.0, 2)

            total_type = a.call_count + a.put_count
            call_share = (a.call_count / total_type) if total_type else None
            put_share = (a.put_count / total_type) if total_type else None

            enriched.append(
                {
                    "ticker": a.ticker,
                    "trade_count": a.trade_count,
                    "total_abs_premium": round(a.total_abs_premium, 2),
                    "call_count": a.call_count,
                    "put_count": a.put_count,
                    "call_share": call_share,
                    "put_share": put_share,
                    "flow_sentiment": sent,
                    "confirmation_score": conf,
                }
            )

        # 3) Optional: Massive handoff (delta-based strike pick) for top few tickers.
        massive_key = os.getenv("MASSIVE_API_KEY")
        massive_picks = {}
        if massive_key and MassiveClient is not None:
            massive = MassiveClient(api_key=massive_key)
            exp_gte = (datetime.now() + timedelta(days=20)).date().isoformat()
            for row in enriched[:delta_pick_n]:
                t = row["ticker"]
                try:
                    # Choose put by default (useful for credit spreads / hedges); 0.30 delta
                    pick = massive.get_delta_for_strike_selection(
                        t, target_delta=0.30, option_type="put", expiration_gte=exp_gte
                    )
                    massive_picks[t] = pick
                except Exception as e:
                    massive_picks[t] = {"error": str(e)}
            try:
                massive.flush_metrics()
            except Exception:
                pass

        if uw is not None:
            try:
                uw.flush_metrics()
            except Exception:
                pass

        result = {
            "ts": datetime.now().isoformat(),
            "source": source,
            "top": enriched,
            "massive_delta_picks": massive_picks,
        }

        out_path = os.path.join(trading_dir, "logs", "uw_flow_scoring_latest.json")
        _atomic_write_json(out_path, result)
        return result

    finally:
        try:
            lock_f.close()
        except Exception:
            pass


if __name__ == "__main__":
    res = run()
    print(json.dumps(res, indent=2))
