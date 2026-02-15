"""UW flow -> strike suggestion (Massive greeks)

Experiment goal (<=55m):
- Pull recent UW whale trades (flow-alerts)
- Aggregate by ticker -> simple directional score
- For top tickers, use Massive greeks to pick a short strike near target delta

This is a PROTOTYPE. It intentionally limits API calls.

Run:
  cd trading
  python -m experiments.uw_flow_to_strike_suggest --min-premium 200000 --top 5

Env:
  UNUSUAL_WHALES_API_KEY
  MASSIVE_API_KEY

Outputs:
  trading/logs/experiments/uw_flow_to_strike_suggest_latest.{json,md}
"""

from __future__ import annotations

import argparse
import json
import os
from dataclasses import dataclass
from datetime import date, datetime, timedelta
from typing import Any, Dict, List, Optional, Tuple

# When executed as module (python -m experiments.foo) from trading/, relative imports work.
from unusual_whales import UnusualWhalesClient
from massive_client import MassiveClient
from utils.env import load_simple_env_files
from utils.lock import LockBusy, file_lock
from utils.logger import setup_logger


@dataclass
class TickerScore:
    ticker: str
    n_trades: int
    total_premium: float
    bullish_premium: float
    bearish_premium: float

    @property
    def net_premium(self) -> float:
        return self.bullish_premium - self.bearish_premium

    @property
    def bullish_ratio(self) -> float:
        denom = self.bullish_premium + self.bearish_premium
        return (self.bullish_premium / denom) if denom else 0.0

    @property
    def direction(self) -> str:
        # Coarse: if net premium is positive and bullish_ratio > 0.55 -> bullish, vice versa.
        if self.net_premium > 0 and self.bullish_ratio >= 0.55:
            return "BULLISH"
        if self.net_premium < 0 and self.bullish_ratio <= 0.45:
            return "BEARISH"
        return "MIXED"


def _f(x: Any, default: float = 0.0) -> float:
    if x is None:
        return default
    if isinstance(x, (int, float)):
        return float(x)
    try:
        return float(str(x).replace(",", "").strip())
    except Exception:
        return default


def _extract_trade_fields(trade: Dict[str, Any]) -> Tuple[Optional[str], float, str]:
    """Return (ticker, premium, side).

    UW payloads vary; we support a few common keys.
    side is 'bullish'|'bearish'|'unknown'
    """

    ticker = trade.get("ticker_symbol") or trade.get("ticker") or trade.get("symbol")

    premium = (
        trade.get("premium")
        or trade.get("total_premium")
        or trade.get("cost_basis")
        or trade.get("price")
    )
    premium_f = _f(premium, 0.0)

    # side / sentiment
    side_raw = (
        str(trade.get("sentiment") or trade.get("side") or trade.get("direction") or "")
        .strip()
        .lower()
    )

    # Common UW values: 'bullish', 'bearish'; sometimes 'BULLISH', etc.
    if "bull" in side_raw or side_raw in {"call", "buy"}:
        side = "bullish"
    elif "bear" in side_raw or side_raw in {"put", "sell"}:
        side = "bearish"
    else:
        side = "unknown"

    return ticker, premium_f, side


def score_from_whale_trades(trades: List[Dict[str, Any]]) -> List[TickerScore]:
    by: Dict[str, TickerScore] = {}

    for t in trades:
        ticker, prem, side = _extract_trade_fields(t)
        if not ticker:
            continue
        if ticker not in by:
            by[ticker] = TickerScore(
                ticker=ticker,
                n_trades=0,
                total_premium=0.0,
                bullish_premium=0.0,
                bearish_premium=0.0,
            )
        s = by[ticker]
        s.n_trades += 1
        s.total_premium += prem
        if side == "bullish":
            s.bullish_premium += prem
        elif side == "bearish":
            s.bearish_premium += prem

    # Rank by absolute net premium then total premium as tiebreak.
    scores = list(by.values())
    scores.sort(key=lambda x: (abs(x.net_premium), x.total_premium), reverse=True)
    return scores


def pick_expiration(contracts: List[Dict[str, Any]], *, min_dte: int) -> Optional[str]:
    """Pick the nearest expiration with >= min_dte days to expiry."""
    today = date.today()
    exps = sorted({c.get("expiration_date") for c in contracts if c.get("expiration_date")})
    for e in exps:
        try:
            d = date.fromisoformat(e)
        except Exception:
            continue
        if (d - today).days >= min_dte:
            return e
    return exps[0] if exps else None


def suggest_short_strike(
    massive: MassiveClient,
    *,
    ticker: str,
    option_type: str,
    target_abs_delta: float = 0.30,
    min_dte: int = 7,
    max_candidates: int = 25,
) -> Dict[str, Any]:
    """Cheap strike picker: sample a small subset of chain + fetch greeks."""

    quote = massive.get_stock_quote(ticker) or {}
    spot = _f(quote.get("day", {}).get("c"), 0.0)

    chain = massive.get_options_chain(ticker)
    if not chain:
        return {"ticker": ticker, "error": "no_chain"}

    exp = pick_expiration(chain, min_dte=min_dte)
    if not exp:
        return {"ticker": ticker, "error": "no_expiration"}

    # Filter contracts to selected expiration + type.
    filtered = [
        c
        for c in chain
        if (c.get("expiration_date") == exp)
        and (str(c.get("contract_type") or "").lower() == option_type.lower())
    ]

    # If we have spot, keep strikes within +-15% to control API calls.
    if spot > 0:
        lo = spot * 0.85
        hi = spot * 1.15
        filtered = [c for c in filtered if lo <= _f(c.get("strike_price"), 0.0) <= hi]

    # Take a spread of strikes across the range.
    filtered.sort(key=lambda c: _f(c.get("strike_price"), 0.0))
    if len(filtered) > max_candidates:
        step = max(1, len(filtered) // max_candidates)
        filtered = filtered[::step][:max_candidates]

    best = None
    best_diff = 1e9

    for c in filtered:
        strike = _f(c.get("strike_price"), 0.0)
        if strike <= 0:
            continue

        greeks = massive.get_greeks(ticker, strike, exp, option_type)
        if not greeks:
            continue

        delta = abs(_f(greeks.get("delta"), 0.0))
        diff = abs(delta - target_abs_delta)
        if diff < best_diff:
            best_diff = diff
            best = {
                "ticker": ticker,
                "expiration": exp,
                "option_type": option_type,
                "spot": spot,
                "strike": strike,
                "delta": _f(greeks.get("delta"), 0.0),
                "iv": _f(greeks.get("implied_volatility"), 0.0),
                "last_quote": greeks.get("last_quote"),
                "delta_diff": diff,
            }

    return best or {"ticker": ticker, "expiration": exp, "option_type": option_type, "spot": spot, "error": "no_greeks"}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--min-premium", type=float, default=200_000)
    parser.add_argument("--top", type=int, default=5)
    parser.add_argument("--min-dte", type=int, default=7)
    parser.add_argument("--target-delta", type=float, default=0.30)
    args = parser.parse_args()

    logger = setup_logger(name="uw_flow_to_strike_suggest")

    base_dir = os.path.dirname(os.path.abspath(__file__))
    trading_dir = os.path.dirname(base_dir)

    # Load local envs if present (without overriding existing env).
    load_simple_env_files([
        os.path.join(trading_dir, ".env"),
        os.path.expanduser("~/.openclaw/trading.env"),
    ])

    uw_key = os.getenv("UNUSUAL_WHALES_API_KEY")
    massive_key = os.getenv("MASSIVE_API_KEY")

    if not uw_key or not massive_key:
        raise SystemExit("Missing UNUSUAL_WHALES_API_KEY or MASSIVE_API_KEY in env")

    out_dir = os.path.join(trading_dir, "logs", "experiments")
    os.makedirs(out_dir, exist_ok=True)

    lock_path = os.path.join(trading_dir, "logs", "locks", "uw_flow_to_strike_suggest.lock")

    try:
        with file_lock(lock_path, timeout_s=0.0):
            uw = UnusualWhalesClient(api_key=uw_key)
            massive = MassiveClient(api_key=massive_key)

            trades = uw.get_whale_trades(min_premium=args.min_premium)
            scores = score_from_whale_trades(trades)
            top = scores[: max(1, args.top)]

            recs: List[Dict[str, Any]] = []
            for s in top:
                if s.direction == "BULLISH":
                    # bullish bias -> sell put spread; choose short put strike
                    opt_type = "put"
                elif s.direction == "BEARISH":
                    # bearish bias -> sell call spread; choose short call strike
                    opt_type = "call"
                else:
                    # mixed -> skip strike pick; still include score
                    opt_type = ""

                rec: Dict[str, Any] = {
                    "ticker": s.ticker,
                    "n_trades": s.n_trades,
                    "total_premium": s.total_premium,
                    "bullish_premium": s.bullish_premium,
                    "bearish_premium": s.bearish_premium,
                    "net_premium": s.net_premium,
                    "bullish_ratio": s.bullish_ratio,
                    "direction": s.direction,
                    "short_strike_suggestion": None,
                }

                if opt_type:
                    rec["short_strike_suggestion"] = suggest_short_strike(
                        massive,
                        ticker=s.ticker,
                        option_type=opt_type,
                        target_abs_delta=args.target_delta,
                        min_dte=args.min_dte,
                    )

                recs.append(rec)

            now = datetime.now()
            payload = {
                "ts": now.isoformat(),
                "params": vars(args),
                "n_trades": len(trades),
                "top": recs,
            }

            json_path = os.path.join(out_dir, "uw_flow_to_strike_suggest_latest.json")
            md_path = os.path.join(out_dir, "uw_flow_to_strike_suggest_latest.md")

            with open(json_path, "w") as f:
                json.dump(payload, f, indent=2)

            lines = []
            lines.append("# UW Flow → Massive Strike Suggest (prototype)")
            lines.append("")
            lines.append(f"- ts: {now.isoformat()}")
            lines.append(f"- min_premium: {args.min_premium:,.0f}")
            lines.append(f"- top: {args.top}")
            lines.append(f"- n_trades: {len(trades)}")
            lines.append("")

            for r in recs:
                lines.append(f"## {r['ticker']}")
                lines.append(f"- direction: {r['direction']}")
                lines.append(f"- net_premium: ${r['net_premium']:,.0f}")
                lines.append(f"- bullish_ratio: {r['bullish_ratio']:.2f}")
                s = r.get("short_strike_suggestion")
                if not s:
                    lines.append("- strike: (skipped)")
                elif s.get("error"):
                    lines.append(f"- strike: error={s['error']} (exp={s.get('expiration')})")
                else:
                    lines.append(
                        f"- strike: {s['option_type'].upper()} {s['expiration']} {s['strike']} (spot={s.get('spot', 0):.2f}, delta={s.get('delta', 0):.2f}, iv={s.get('iv', 0):.2f})"
                    )
                lines.append("")

            with open(md_path, "w") as f:
                f.write("\n".join(lines) + "\n")

            logger.info(f"Wrote {json_path}")
            logger.info(f"Wrote {md_path}")

            # Reduce risk of noisy metrics accumulation if these are called in cron loops.
            try:
                massive.flush_metrics()
                uw.flush_metrics()
            except Exception:
                pass

            return payload

    except LockBusy as e:
        logger.warning(str(e) + " (skipping)")
        return {"skipped": True, "reason": str(e)}


if __name__ == "__main__":
    main()
