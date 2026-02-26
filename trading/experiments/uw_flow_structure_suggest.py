"""UnusualWhales flow -> Massive chain/greeks -> structure suggestion (prototype).

Goal: take recent flow for a ticker, infer directional bias, then pick a
simple debit spread candidate (ATM-ish long leg + wing) using Massive Greeks.

This is intentionally small + robust:
- loads .env files (cron-safe)
- uses a lockfile (prevents overlapping hourly runs)
- limits API calls via sampling + strike window

Outputs JSON with:
- flow sentiment/score
- suggested expiration + strikes
- greeks snapshot for long leg

Usage:
  python -m trading.experiments.uw_flow_structure_suggest --tickers SPY TSLA

Env:
  UNUSUAL_WHALES_API_KEY
  MASSIVE_API_KEY
"""

from __future__ import annotations

import argparse
import json
import os
from dataclasses import dataclass
from datetime import date, datetime, timedelta
from typing import Any, Dict, List, Optional, Tuple

from trading.massive_client import MassiveClient
from trading.unusual_whales import UnusualWhalesClient
from trading.utils.env import load_simple_env_files
from trading.utils.lock import file_lock, LockBusy


@dataclass
class SpreadSuggestion:
    ticker: str
    direction: str  # BULLISH/BEARISH/NEUTRAL
    confirmation_score: float
    expiration: str
    long_strike: float
    short_strike: float
    option_type: str  # call/put
    long_leg_greeks: Dict[str, Any]


def _iso(d: date) -> str:
    return d.isoformat()


def _pick_expirations(chain: List[Dict[str, Any]], *, min_dte: int, max_dte: int) -> List[str]:
    """Return unique expirations within a DTE window, sorted earliest-first."""
    today = date.today()
    expirations = set()
    for c in chain:
        exp = c.get("expiration_date")
        if not exp:
            continue
        try:
            exp_d = date.fromisoformat(exp)
        except Exception:
            continue
        dte = (exp_d - today).days
        if min_dte <= dte <= max_dte:
            expirations.add(exp)
    return sorted(expirations)


def _filter_chain(
    chain: List[Dict[str, Any]],
    *,
    option_type: str,
    expiration: str,
    underlying_px: float,
    strike_window_pct: float = 0.08,
) -> List[Dict[str, Any]]:
    """Keep contracts matching type+expiration and near underlying price."""
    lo = underlying_px * (1.0 - strike_window_pct)
    hi = underlying_px * (1.0 + strike_window_pct)
    out = []
    for c in chain:
        if c.get("expiration_date") != expiration:
            continue
        if str(c.get("contract_type", "")).lower() != option_type:
            continue
        strike = c.get("strike_price")
        if strike is None:
            continue
        try:
            strike_f = float(strike)
        except Exception:
            continue
        if lo <= strike_f <= hi:
            out.append(c)
    # Sort by distance from underlying (ATM-first)
    out.sort(key=lambda c: abs(float(c.get("strike_price", 0.0)) - underlying_px))
    return out


def _choose_spread_strikes(
    *,
    option_type: str,
    underlying_px: float,
    long_strike: float,
) -> Tuple[float, float]:
    """Very simple wing selection: one increment further OTM by % of underlying."""
    # Rule of thumb: ~2% wing for index/large caps; clamp to min 1.
    wing = max(1.0, round(underlying_px * 0.02, 0))
    if option_type == "call":
        return (long_strike, float(long_strike + wing))
    return (long_strike, float(long_strike - wing))


def suggest_for_ticker(
    *,
    ticker: str,
    uw: UnusualWhalesClient,
    massive: MassiveClient,
    min_confirmation: float = 45.0,
) -> Optional[SpreadSuggestion]:
    sent = uw.analyze_flow_sentiment(ticker)
    score = float(uw.get_confirmation_score(ticker))

    direction = sent.get("sentiment", "NEUTRAL")
    if direction not in {"BULLISH", "BEARISH"}:
        return None
    if score < min_confirmation:
        return None

    option_type = "call" if direction == "BULLISH" else "put"

    quote = massive.get_stock_quote(ticker)
    if not quote:
        return None
    underlying_px = float(quote.get("day", {}).get("c", 0.0) or 0.0)
    if underlying_px <= 0:
        return None

    # Pull chain once, then work off it (avoid per-exp calls).
    chain = massive.get_options_chain(ticker)
    if not chain:
        return None

    expirations = _pick_expirations(chain, min_dte=7, max_dte=35)
    if not expirations:
        return None
    expiration = expirations[0]  # earliest within window

    # Sample near-ATM contracts to find closest to ~0.30 delta.
    candidates = _filter_chain(
        chain,
        option_type=option_type,
        expiration=expiration,
        underlying_px=underlying_px,
        strike_window_pct=0.10,
    )[:35]  # hard cap to limit greeks requests

    best: Optional[Tuple[Dict[str, Any], Dict[str, Any], float]] = None
    target_delta = 0.30

    for c in candidates:
        strike = float(c.get("strike_price"))
        g = massive.get_greeks(ticker, strike, expiration, option_type)
        if not g:
            continue
        delta = abs(float(g.get("delta") or 0.0))
        diff = abs(delta - target_delta)
        if best is None or diff < best[2]:
            best = (c, g, diff)

    if not best:
        return None

    best_contract, best_greeks, _ = best
    long_strike = float(best_contract.get("strike_price"))
    long_strike, short_strike = _choose_spread_strikes(
        option_type=option_type, underlying_px=underlying_px, long_strike=long_strike
    )

    return SpreadSuggestion(
        ticker=ticker,
        direction=direction,
        confirmation_score=score,
        expiration=expiration,
        long_strike=long_strike,
        short_strike=short_strike,
        option_type=option_type,
        long_leg_greeks=best_greeks,
    )


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--tickers", nargs="+", required=True)
    ap.add_argument("--out", default="")
    ap.add_argument("--min-confirmation", type=float, default=45.0)
    ap.add_argument("--lock", default="/tmp/toolstack/uw_flow_structure.lock")
    args = ap.parse_args()

    load_simple_env_files([
        os.path.join(os.getcwd(), ".env"),
        os.path.join(os.path.dirname(__file__), "..", ".env"),
    ])

    uw_key = os.environ.get("UNUSUAL_WHALES_API_KEY")
    massive_key = os.environ.get("MASSIVE_API_KEY")

    # Fallback to trading.config defaults (used in this repo for local/dev).
    if not uw_key or not massive_key:
        try:
            from trading.config import config as trading_config

            uw_key = uw_key or getattr(trading_config, "unusual_whales_api_key", None)
            massive_key = massive_key or getattr(trading_config, "massive_api_key", None)
        except Exception:
            pass

    if not uw_key or not massive_key:
        raise SystemExit("Missing UNUSUAL_WHALES_API_KEY or MASSIVE_API_KEY")

    try:
        with file_lock(args.lock, timeout_s=0.0):
            uw = UnusualWhalesClient(uw_key)
            massive = MassiveClient(massive_key)

            out: Dict[str, Any] = {
                "ts": datetime.utcnow().isoformat() + "Z",
                "min_confirmation": args.min_confirmation,
                "results": [],
            }

            for t in args.tickers:
                t = t.upper().strip()
                if not t:
                    continue
                sug = suggest_for_ticker(
                    ticker=t,
                    uw=uw,
                    massive=massive,
                    min_confirmation=args.min_confirmation,
                )
                if not sug:
                    continue
                out["results"].append({
                    "ticker": sug.ticker,
                    "direction": sug.direction,
                    "confirmation_score": sug.confirmation_score,
                    "expiration": sug.expiration,
                    "option_type": sug.option_type,
                    "long_strike": sug.long_strike,
                    "short_strike": sug.short_strike,
                    "long_leg_greeks": sug.long_leg_greeks,
                })

            # Best-effort metrics flush
            try:
                uw.flush_metrics()
                massive.flush_metrics()
            except Exception:
                pass

            payload = json.dumps(out, indent=2, sort_keys=True)
            if args.out:
                os.makedirs(os.path.dirname(args.out), exist_ok=True)
                with open(args.out, "w") as f:
                    f.write(payload + "\n")
            else:
                print(payload)

    except LockBusy as e:
        print(str(e))
        return 2

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
