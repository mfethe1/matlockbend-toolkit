"""Toolstack Lab Experiment: UnusualWhales flow -> Massive strike/structure proposal

Goal
- Pull recent UnusualWhales whale flow.
- Pick the highest-activity ticker.
- Use Massive options chain + Greeks snapshots to select a simple vertical spread
  (directional credit spread) based on flow sentiment.

This is intentionally lightweight (rate-limit friendly) and designed to run in <1 minute
for a single ticker.

Run:
  python trading/experiments/uw_flow_to_structure.py

Outputs:
  - stdout summary
  - JSON result (optional) via --out

Notes
- This script is a prototype; it does NOT place trades.
"""

from __future__ import annotations

import argparse
import json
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
class FlowPick:
    ticker: str
    trade_count: int
    confirmation_score: float
    sentiment: str
    confidence: float
    net_premium: float


@dataclass
class Leg:
    option_type: str  # 'put' or 'call'
    expiration: str  # YYYY-MM-DD
    strike: float
    delta: float
    iv: float


@dataclass
class SpreadProposal:
    ticker: str
    underlying_price: float
    direction: str  # 'BULLISH'|'BEARISH'
    structure: str  # 'put_credit_spread'|'call_credit_spread'
    short_leg: Leg
    long_leg: Leg
    notes: List[str]


def pick_top_flow_ticker(uw: UnusualWhalesClient, min_premium: float) -> Optional[FlowPick]:
    trades = uw.get_whale_trades(min_premium=min_premium)
    if not trades:
        return None

    counts: Dict[str, int] = {}
    for t in trades:
        ticker = (
            t.get("ticker")
            or t.get("ticker_symbol")
            or t.get("symbol")
            or ""
        )
        ticker = str(ticker).upper().strip()
        if ticker:
            counts[ticker] = counts.get(ticker, 0) + 1

    if not counts:
        return None

    top_ticker, top_count = max(counts.items(), key=lambda kv: kv[1])
    s = uw.analyze_flow_sentiment(top_ticker)
    score = uw.get_confirmation_score(top_ticker)

    return FlowPick(
        ticker=top_ticker,
        trade_count=top_count,
        confirmation_score=score,
        sentiment=s["sentiment"],
        confidence=float(s["confidence"]),
        net_premium=float(s["net_premium"]),
    )


def choose_expiration(chain: List[Dict[str, Any]], min_dte: int, max_dte: int) -> Optional[str]:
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
        # Choose the nearest expiration >= min_dte
        if best is None or dte < best[0]:
            best = (dte, exp)
    return best[1] if best else None


def score_contracts_by_delta(
    massive: MassiveClient,
    ticker: str,
    contracts: List[Dict[str, Any]],
    option_type: str,
    expiration: str,
    underlying_px: float,
    target_delta: float,
    *,
    strike_lt: float | None = None,
    strike_gt: float | None = None,
    max_greeks_calls: int = 25,
) -> Optional[Leg]:
    # Filter to expiration + type, then restrict strikes to a sane neighborhood.
    neighborhood = 0.25  # +/-25% of underlying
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

    # Prefer strikes closer to ATM first to reduce greeks calls.
    subset.sort(key=lambda c: abs(_safe_float(c.get("strike_price")) - underlying_px))

    best: Optional[Tuple[float, Leg]] = None
    calls = 0
    for c in subset:
        if calls >= max_greeks_calls:
            break
        strike = _safe_float(c.get("strike_price"))
        g = massive.get_greeks(ticker, strike, expiration, option_type)
        calls += 1
        if not g:
            continue
        delta = abs(_safe_float(g.get("delta")))
        diff = abs(delta - target_delta)

        leg = Leg(
            option_type=option_type,
            expiration=expiration,
            strike=float(strike),
            delta=float(_safe_float(g.get("delta"))),
            iv=float(_safe_float(g.get("implied_volatility"))),
        )

        if best is None or diff < best[0]:
            best = (diff, leg)

    return best[1] if best else None


def propose_credit_spread(
    massive: MassiveClient,
    flow: FlowPick,
    min_dte: int,
    max_dte: int,
) -> Optional[SpreadProposal]:
    quote = massive.get_stock_quote(flow.ticker)
    if not quote:
        return None

    underlying_px = _safe_float(quote.get("day", {}).get("c"), 0.0)
    if underlying_px <= 0:
        return None

    today = datetime.now().date()
    exp_gte = (today + timedelta(days=min_dte)).strftime("%Y-%m-%d")
    exp_lte = (today + timedelta(days=max_dte)).strftime("%Y-%m-%d")

    chain = massive.get_options_chain(flow.ticker, expiration_gte=exp_gte, expiration_lte=exp_lte)
    if not chain:
        return None

    expiration = choose_expiration(chain, min_dte=min_dte, max_dte=max_dte)
    if not expiration:
        return None

    # Translate flow sentiment to a basic directional credit spread.
    # BULLISH => sell put spread (short put ~0.30d, long put ~0.15d)
    # BEARISH => sell call spread (short call ~0.30d, long call ~0.15d)
    direction = flow.sentiment
    if direction == "BEARISH":
        option_type = "call"
        structure = "call_credit_spread"
    else:
        # Treat NEUTRAL as BULLISH for now (prototype default); we note it.
        option_type = "put"
        structure = "put_credit_spread"

    short_leg = score_contracts_by_delta(
        massive,
        flow.ticker,
        chain,
        option_type=option_type,
        expiration=expiration,
        underlying_px=underlying_px,
        target_delta=0.30,
        max_greeks_calls=25,
    )
    if not short_leg:
        return None

    # Enforce vertical width directionality:
    # - put credit: long strike < short strike
    # - call credit: long strike > short strike
    if option_type == "put":
        long_leg = score_contracts_by_delta(
            massive,
            flow.ticker,
            chain,
            option_type=option_type,
            expiration=expiration,
            underlying_px=underlying_px,
            target_delta=0.15,
            strike_lt=short_leg.strike,
            max_greeks_calls=25,
        )
    else:
        long_leg = score_contracts_by_delta(
            massive,
            flow.ticker,
            chain,
            option_type=option_type,
            expiration=expiration,
            underlying_px=underlying_px,
            target_delta=0.15,
            strike_gt=short_leg.strike,
            max_greeks_calls=25,
        )
    if not long_leg:
        return None

    notes: List[str] = []
    if direction == "NEUTRAL":
        notes.append("Flow sentiment came back NEUTRAL; using bullish default (put credit) for prototype.")
    notes.append("Prototype only: no pricing/edge checks; add credit, width, and liquidity gates next.")

    return SpreadProposal(
        ticker=flow.ticker,
        underlying_price=float(underlying_px),
        direction=direction,
        structure=structure,
        short_leg=short_leg,
        long_leg=long_leg,
        notes=notes,
    )


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--min-premium", type=float, default=100_000)
    ap.add_argument("--min-dte", type=int, default=21)
    ap.add_argument("--max-dte", type=int, default=45)
    ap.add_argument("--out", type=str, default="")
    args = ap.parse_args()

    uw = UnusualWhalesClient(api_key=config.unusual_whales_api_key, base_url=config.unusual_whales_base_url)
    massive = MassiveClient(api_key=config.massive_api_key, base_url=config.massive_base_url)

    flow_pick = pick_top_flow_ticker(uw, min_premium=args.min_premium)
    if not flow_pick:
        print("No whale flow returned (or could not parse tickers).")
        return 2

    proposal = propose_credit_spread(massive, flow_pick, min_dte=args.min_dte, max_dte=args.max_dte)
    if not proposal:
        print(f"Top flow ticker: {flow_pick.ticker} (count={flow_pick.trade_count})")
        print("Could not build a spread proposal (chain/greeks missing or API error).")
        if args.out:
            with open(args.out, "w") as f:
                json.dump({"flow_pick": asdict(flow_pick), "proposal": None}, f, indent=2)
        return 3

    payload = {"flow_pick": asdict(flow_pick), "proposal": asdict(proposal)}

    print("=== UW -> Massive Prototype ===")
    print(f"Ticker: {proposal.ticker}")
    print(f"Underlying: {proposal.underlying_price:.2f}")
    print(f"Flow sentiment: {flow_pick.sentiment} (conf={flow_pick.confidence:.2f})")
    print(f"Confirmation score: {flow_pick.confirmation_score:.1f}")
    print(f"Structure: {proposal.structure}")
    print(
        f"Short {proposal.short_leg.option_type.upper()} {proposal.short_leg.expiration} {proposal.short_leg.strike} "
        f"(delta={proposal.short_leg.delta:.3f}, iv={proposal.short_leg.iv:.3f})"
    )
    print(
        f"Long  {proposal.long_leg.option_type.upper()} {proposal.long_leg.expiration} {proposal.long_leg.strike} "
        f"(delta={proposal.long_leg.delta:.3f}, iv={proposal.long_leg.iv:.3f})"
    )
    for n in proposal.notes:
        print(f"Note: {n}")

    if args.out:
        with open(args.out, "w") as f:
            json.dump(payload, f, indent=2)
        print(f"Wrote: {args.out}")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
