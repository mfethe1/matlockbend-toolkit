"""Toolstack Lab Experiment: UW flow -> feature extraction -> spread scoring

Goal
- Pull UnusualWhales whale flow alerts.
- Aggregate tickers by activity.
- For top N tickers, propose a simple credit spread using Massive chain+greeks.
- Add *pricing + liquidity gates* using Massive option snapshot last_quote (bid/ask).
- Produce a ranked list (best candidate first).

This stays lightweight by:
- limiting to top N tickers
- using a small number of greeks calls per leg selection

Run:
  python3 trading/experiments/uw_flow_scored_spreads.py --top-n 3 --min-premium 100000 --out /tmp/out.json

Notes
- Prototype only. Does NOT place trades.
- Scoring is heuristic and intended for iteration.
"""

from __future__ import annotations

import argparse
import json
import os
import fcntl
from dataclasses import dataclass, asdict
from datetime import datetime, timedelta
from typing import Any, Dict, List, Optional, Tuple

from trading.config import config
from trading.massive_client import MassiveClient
from trading.unusual_whales import UnusualWhalesClient


def _safe_float(v: Any, default: float = 0.0) -> float:
    try:
        if v is None:
            return default
        if isinstance(v, (int, float)):
            return float(v)
        return float(str(v).replace(",", "").strip())
    except Exception:
        return default


@dataclass
class Candidate:
    ticker: str
    trade_count: int
    flow_sentiment: str
    flow_confidence: float
    confirmation_score: float
    net_premium: float


@dataclass
class Leg:
    option_type: str  # call|put
    expiration: str  # YYYY-MM-DD
    strike: float
    delta: float
    iv: float
    bid: float
    ask: float


@dataclass
class Spread:
    ticker: str
    underlying: float
    direction: str
    structure: str
    dte: int
    short_leg: Leg
    long_leg: Leg
    credit_mid: float
    bid_ask_rel_width: float
    score: float
    gates_passed: bool
    gate_fail_reasons: List[str]
    notes: List[str]


def pick_top_candidates(uw: UnusualWhalesClient, *, min_premium: float, top_n: int) -> List[Candidate]:
    trades = uw.get_whale_trades(min_premium=min_premium) or []
    counts: Dict[str, int] = {}
    for t in trades:
        ticker = (t.get("ticker") or t.get("ticker_symbol") or t.get("symbol") or "")
        ticker = str(ticker).upper().strip()
        if ticker:
            counts[ticker] = counts.get(ticker, 0) + 1

    ranked = sorted(counts.items(), key=lambda kv: kv[1], reverse=True)[:top_n]

    out: List[Candidate] = []
    for ticker, cnt in ranked:
        s = uw.analyze_flow_sentiment(ticker)
        conf_score = uw.get_confirmation_score(ticker)
        out.append(
            Candidate(
                ticker=ticker,
                trade_count=int(cnt),
                flow_sentiment=str(s.get("sentiment", "NEUTRAL")),
                flow_confidence=float(s.get("confidence", 0.0)),
                confirmation_score=float(conf_score),
                net_premium=float(s.get("net_premium", 0.0)),
            )
        )
    return out


def choose_expiration(chain: List[Dict[str, Any]], *, min_dte: int, max_dte: int) -> Optional[str]:
    today = datetime.now().date()
    expirations = sorted({c.get("expiration_date") for c in chain if c.get("expiration_date")})
    best: Optional[Tuple[int, str]] = None
    for exp in expirations:
        try:
            d = datetime.strptime(exp, "%Y-%m-%d").date()
        except Exception:
            continue
        dte = (d - today).days
        if dte < min_dte or dte > max_dte:
            continue
        if best is None or dte < best[0]:
            best = (dte, exp)
    return best[1] if best else None


def _get_leg_with_quote(
    massive: MassiveClient,
    ticker: str,
    strike: float,
    expiration: str,
    option_type: str,
) -> Optional[Leg]:
    g = massive.get_greeks(ticker, strike, expiration, option_type)
    if not g:
        return None
    q = g.get("last_quote", {}) or {}
    bid = _safe_float(q.get("bid"), 0.0)
    ask = _safe_float(q.get("ask"), 0.0)
    return Leg(
        option_type=option_type,
        expiration=expiration,
        strike=float(strike),
        delta=float(_safe_float(g.get("delta"))),
        iv=float(_safe_float(g.get("implied_volatility"))),
        bid=float(bid),
        ask=float(ask),
    )


def score_contracts_by_delta(
    massive: MassiveClient,
    ticker: str,
    contracts: List[Dict[str, Any]],
    *,
    option_type: str,
    expiration: str,
    underlying_px: float,
    target_delta: float,
    strike_lt: float | None = None,
    strike_gt: float | None = None,
    max_greeks_calls: int = 15,
) -> Optional[Leg]:
    neighborhood = 0.25
    min_strike = underlying_px * (1 - neighborhood)
    max_strike = underlying_px * (1 + neighborhood)

    subset = []
    for c in contracts:
        if str(c.get("contract_type", "")).lower() != option_type:
            continue
        if c.get("expiration_date") != expiration:
            continue
        strike = _safe_float(c.get("strike_price"))
        if not (min_strike <= strike <= max_strike):
            continue
        if strike_lt is not None and not (strike < strike_lt):
            continue
        if strike_gt is not None and not (strike > strike_gt):
            continue
        subset.append(c)

    subset.sort(key=lambda c: abs(_safe_float(c.get("strike_price")) - underlying_px))

    best: Optional[Tuple[float, Leg]] = None
    calls = 0
    for c in subset:
        if calls >= max_greeks_calls:
            break
        strike = _safe_float(c.get("strike_price"))
        leg = _get_leg_with_quote(massive, ticker, strike, expiration, option_type)
        calls += 1
        if not leg:
            continue
        delta = abs(leg.delta)
        diff = abs(delta - target_delta)
        if best is None or diff < best[0]:
            best = (diff, leg)

    return best[1] if best else None


def _calc_dte(expiration: str) -> int:
    try:
        d = datetime.strptime(expiration, "%Y-%m-%d").date()
        return (d - datetime.now().date()).days
    except Exception:
        return -1


def propose_and_score(
    massive: MassiveClient,
    c: Candidate,
    *,
    min_dte: int,
    max_dte: int,
) -> Optional[Spread]:
    quote = massive.get_stock_quote(c.ticker)
    if not quote:
        return None
    underlying = _safe_float(quote.get("day", {}).get("c"), 0.0)
    if underlying <= 0:
        return None

    today = datetime.now().date()
    exp_gte = (today + timedelta(days=min_dte)).strftime("%Y-%m-%d")
    exp_lte = (today + timedelta(days=max_dte)).strftime("%Y-%m-%d")
    chain = massive.get_options_chain(c.ticker, expiration_gte=exp_gte, expiration_lte=exp_lte)
    if not chain:
        return None

    expiration = choose_expiration(chain, min_dte=min_dte, max_dte=max_dte)
    if not expiration:
        return None

    direction = c.flow_sentiment
    if direction == "BEARISH":
        option_type = "call"
        structure = "call_credit_spread"
    else:
        option_type = "put"
        structure = "put_credit_spread"

    short_leg = score_contracts_by_delta(
        massive,
        c.ticker,
        chain,
        option_type=option_type,
        expiration=expiration,
        underlying_px=underlying,
        target_delta=0.30,
        max_greeks_calls=15,
    )
    if not short_leg:
        return None

    if option_type == "put":
        long_leg = score_contracts_by_delta(
            massive,
            c.ticker,
            chain,
            option_type=option_type,
            expiration=expiration,
            underlying_px=underlying,
            target_delta=0.15,
            strike_lt=short_leg.strike,
            max_greeks_calls=15,
        )
    else:
        long_leg = score_contracts_by_delta(
            massive,
            c.ticker,
            chain,
            option_type=option_type,
            expiration=expiration,
            underlying_px=underlying,
            target_delta=0.15,
            strike_gt=short_leg.strike,
            max_greeks_calls=15,
        )
    if not long_leg:
        return None

    # Pricing: use mid for each leg; credit = short_mid - long_mid
    short_mid = (short_leg.bid + short_leg.ask) / 2 if (short_leg.bid > 0 and short_leg.ask > 0) else 0.0
    long_mid = (long_leg.bid + long_leg.ask) / 2 if (long_leg.bid > 0 and long_leg.ask > 0) else 0.0
    credit = short_mid - long_mid

    # Liquidity: approximate relative width on short leg
    short_width = (short_leg.ask - short_leg.bid) if (short_leg.ask > 0 and short_leg.bid > 0) else 999.0
    short_rel_width = short_width / max(short_mid, 0.01)

    gate_fail: List[str] = []
    # Gates (tunable):
    if short_leg.bid <= 0 or short_leg.ask <= 0:
        gate_fail.append("short_leg_missing_bid_ask")
    if long_leg.bid <= 0 or long_leg.ask <= 0:
        gate_fail.append("long_leg_missing_bid_ask")
    if credit <= 0.10:
        gate_fail.append("credit_too_low")
    if short_rel_width >= 0.35:
        gate_fail.append("short_bid_ask_too_wide")

    dte = _calc_dte(expiration)

    # Heuristic score
    # - reward: confirmation_score, flow_confidence, credit
    # - penalty: wide bid/ask, too-far DTE edges
    score = 0.0
    score += 0.8 * (c.confirmation_score / 100.0)
    score += 0.6 * c.flow_confidence
    score += 0.4 * min(max(credit, 0.0), 3.0) / 3.0
    score -= 0.4 * min(short_rel_width, 1.5)
    if dte > 0:
        # prefer 21-45; penalize distance from 30
        score -= 0.2 * min(abs(dte - 30) / 30.0, 2.0)

    notes: List[str] = []
    if direction == "NEUTRAL":
        notes.append("UW sentiment NEUTRAL; treating as bullish default for prototype.")

    return Spread(
        ticker=c.ticker,
        underlying=float(underlying),
        direction=direction,
        structure=structure,
        dte=int(dte),
        short_leg=short_leg,
        long_leg=long_leg,
        credit_mid=float(credit),
        bid_ask_rel_width=float(short_rel_width),
        score=float(score),
        gates_passed=(len(gate_fail) == 0),
        gate_fail_reasons=gate_fail,
        notes=notes,
    )


def _acquire_lock(lock_path: str):
    """Best-effort single-instance lock to prevent overlapping cron runs."""
    os.makedirs(os.path.dirname(lock_path) or ".", exist_ok=True)
    f = open(lock_path, "w")
    try:
        fcntl.flock(f.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
    except BlockingIOError:
        print(f"Lock busy; another run is active. lock={lock_path}")
        raise SystemExit(0)

    try:
        f.write(f"pid={os.getpid()}\n")
        f.write(f"run_at={datetime.now().isoformat()}\n")
        f.flush()
    except Exception:
        pass

    return f


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--min-premium", type=float, default=100_000)
    ap.add_argument("--top-n", type=int, default=3)
    ap.add_argument("--min-dte", type=int, default=21)
    ap.add_argument("--max-dte", type=int, default=45)
    ap.add_argument("--out", type=str, default="")
    ap.add_argument("--lock-file", type=str, default="/tmp/uw_flow_scored_spreads.lock")
    args = ap.parse_args()

    _lock_fh = _acquire_lock(args.lock_file)

    uw = UnusualWhalesClient(api_key=config.unusual_whales_api_key, base_url=config.unusual_whales_base_url)
    massive = MassiveClient(api_key=config.massive_api_key, base_url=config.massive_base_url)

    cands = pick_top_candidates(uw, min_premium=args.min_premium, top_n=args.top_n)
    if not cands:
        print("No UW whale flow returned (or could not parse tickers).")
        return 2

    spreads: List[Spread] = []
    for c in cands:
        s = propose_and_score(massive, c, min_dte=args.min_dte, max_dte=args.max_dte)
        if s:
            spreads.append(s)

    spreads.sort(key=lambda s: (s.gates_passed, s.score), reverse=True)

    payload = {
        "run_at": datetime.now().isoformat(),
        "params": vars(args),
        "candidates": [asdict(c) for c in cands],
        "spreads": [asdict(s) for s in spreads],
    }

    print("=== UW -> Massive Scored Spreads ===")
    for s in spreads[: min(5, len(spreads))]:
        gate = "PASS" if s.gates_passed else f"FAIL({','.join(s.gate_fail_reasons)})"
        print(
            f"{s.ticker} score={s.score:.3f} gate={gate} credit~{s.credit_mid:.2f} "
            f"relWidth={s.bid_ask_rel_width:.2f} {s.structure} DTE={s.dte}"
        )

    if args.out:
        with open(args.out, "w") as f:
            json.dump(payload, f, indent=2)
        print(f"Wrote: {args.out}")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
