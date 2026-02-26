"""Weekend toolstack lab: UW flow -> feature extraction -> candidate scoring.

Goal: produce a small, testable scoring prototype that merges:
- UnusualWhales whale flow (premium, direction, recency)
- Massive options data (delta-based strike selection + IV)

Outputs JSON for downstream scanners.

Run:
  python -m trading.experiments.flow_candidate_scoring --min-premium 200000 --top 8

Notes:
- Keeps API calls intentionally low (top-N tickers only).
- Designed to be safe to run hourly.
"""

from __future__ import annotations

import argparse
import json
import math
from collections import defaultdict
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

from trading.config import config
from trading.massive_client import MassiveClient
from trading.unusual_whales import UnusualWhalesClient


def _to_float(value: Any, default: float = 0.0) -> float:
    if value is None:
        return default
    if isinstance(value, (int, float)):
        return float(value)
    try:
        return float(str(value).replace(",", "").strip())
    except (TypeError, ValueError):
        return default


def _safe_upper(value: Any) -> str:
    return str(value or "").strip().upper()


def _parse_uw_ticker(trade: Dict[str, Any]) -> str:
    # UW payloads vary; these are the common fields we’ve seen.
    return (
        trade.get("ticker")
        or trade.get("ticker_symbol")
        or trade.get("underlying")
        or trade.get("symbol")
        or ""
    ).strip().upper()


def _direction_from_trade(trade: Dict[str, Any]) -> str:
    """Best-effort direction label for a UW trade: BULLISH/BEARISH/UNKNOWN."""

    option_type = _safe_upper(trade.get("type") or trade.get("option_type"))
    ask_prem = _to_float(trade.get("total_ask_side_prem"), 0.0)
    bid_prem = _to_float(trade.get("total_bid_side_prem"), 0.0)

    if (ask_prem != 0.0) or (bid_prem != 0.0):
        if ask_prem > bid_prem:
            # buying pressure
            return "BULLISH" if option_type == "CALL" else "BEARISH" if option_type == "PUT" else "UNKNOWN"
        if bid_prem > ask_prem:
            # selling pressure
            return "BEARISH" if option_type == "CALL" else "BULLISH" if option_type == "PUT" else "UNKNOWN"

    sentiment = _safe_upper(trade.get("sentiment"))
    if sentiment in {"BULLISH", "BUY"}:
        return "BULLISH"
    if sentiment in {"BEARISH", "SELL", "SHORT"}:
        return "BEARISH"

    return "UNKNOWN"


@dataclass
class Candidate:
    ticker: str
    total_premium: float
    trades: int
    bullish_premium: float
    bearish_premium: float
    net_premium: float
    flow_bias: float  # -1..+1
    flow_score: float  # 0..100
    massive_underlying: Optional[float] = None
    massive_0p30_call_iv: Optional[float] = None
    massive_0p30_put_iv: Optional[float] = None

    # Truth/audit metadata (non-breaking).
    # These keys clarify that the IVs above are selected via ATM-by-strike, not delta.
    massive_iv_contract_selection: Optional[str] = None  # e.g. "ATM_BY_STRIKE"
    massive_iv_contract_details: Optional[Dict[str, Any]] = None

    massive_score: Optional[float] = None
    total_score: Optional[float] = None


def _sigmoid(x: float) -> float:
    # stable-ish sigmoid
    if x >= 0:
        z = math.exp(-x)
        return 1 / (1 + z)
    z = math.exp(x)
    return z / (1 + z)


def score_flow(trades: List[Dict[str, Any]]) -> Tuple[float, float, float, float, float, float]:
    """Return: total_premium, bullish_premium, bearish_premium, net_premium, flow_bias(-1..1), flow_score(0..100)."""

    total_premium = 0.0
    bullish_premium = 0.0
    bearish_premium = 0.0

    for t in trades:
        prem = _to_float(t.get("total_premium"), 0.0)
        if prem == 0.0:
            prem = _to_float(t.get("premium"), 0.0)
        total_premium += prem

        direction = _direction_from_trade(t)
        if direction == "BULLISH":
            bullish_premium += prem
        elif direction == "BEARISH":
            bearish_premium += prem

    net_premium = bullish_premium - bearish_premium
    denom = max(total_premium, 1.0)
    flow_bias = max(-1.0, min(1.0, net_premium / denom))

    # Score components:
    # - premium magnitude (log-scaled)
    # - directional bias
    premium_term = _sigmoid((math.log10(max(total_premium, 1.0)) - 5.0) * 1.4)  # ~100k baseline
    bias_term = abs(flow_bias)  # strength of conviction regardless of direction

    flow_score = 100.0 * (0.65 * premium_term + 0.35 * bias_term)
    return total_premium, bullish_premium, bearish_premium, net_premium, flow_bias, flow_score


def score_massive(
    massive: MassiveClient, ticker: str
) -> Tuple[
    Optional[float],
    Optional[float],
    Optional[float],
    Optional[float],
    Optional[Dict[str, Any]],
    Optional[Dict[str, Any]],
]:
    """Pull a small amount of Massive snapshot data and return: underlying, call_iv, put_iv, massive_score.

    IMPORTANT: We intentionally avoid per-contract Greek lookups (too slow/expensive).
    Instead we use the bulk options snapshot endpoint and pick the closest-to-ATM call/put
    in the first page of results.
    """

    quote = massive.get_stock_quote(ticker)
    underlying = None
    if quote:
        underlying = _to_float(quote.get("day", {}).get("c"), None)

    # Bulk snapshot endpoint gives us a page of contracts with greeks/IV.
    # Docs: /v3/snapshot/options/{ticker}
    url = f"{massive.base_url}/v3/snapshot/options/{ticker}"
    params = {"apiKey": massive.api_key, "limit": 50}

    try:
        resp = massive._get(url, params=params, timeout=12)  # type: ignore[attr-defined]
        resp.raise_for_status()
        data = resp.json()
    except Exception:
        return underlying, None, None, None, None, None

    results = data.get("results", []) if isinstance(data, dict) else []
    if not results or underlying is None:
        return underlying, None, None, None, None, None

    def pick_atm_iv(contract_type: str) -> Tuple[Optional[float], Optional[Dict[str, Any]]]:
        best: Optional[Dict[str, Any]] = None
        best_dist = float("inf")
        for row in results:
            details = row.get("details", {})
            if _safe_upper(details.get("contract_type")) != contract_type:
                continue
            strike = _to_float(details.get("strike_price"), None)
            if strike is None:
                continue
            dist = abs(strike - underlying)
            if dist < best_dist:
                best_dist = dist
                best = row

        if not best:
            return None, None

        iv = _to_float(best.get("implied_volatility"), None)
        details = best.get("details", {}) if isinstance(best, dict) else {}
        details_out: Dict[str, Any] = {
            "contract_selection": "ATM_BY_STRIKE",
            "contract_type": contract_type,
            "strike_price": details.get("strike_price"),
            "expiration_date": details.get("expiration_date"),
        }
        # Best-effort identifiers (Massive payloads can vary).
        if isinstance(details, dict):
            for k in ("ticker", "symbol", "contract_symbol"):
                if details.get(k):
                    details_out["contract_symbol"] = details.get(k)
                    break
        for k in ("ticker", "symbol"):
            if isinstance(best, dict) and best.get(k):
                details_out.setdefault("contract_symbol", best.get(k))
                break

        return iv, details_out

    call_iv, call_details = pick_atm_iv("CALL")
    put_iv, put_details = pick_atm_iv("PUT")

    if call_iv is None and put_iv is None:
        return underlying, call_iv, put_iv, None, call_details, put_details

    iv_values = [v for v in [call_iv, put_iv] if v is not None]
    iv_avg = sum(iv_values) / max(len(iv_values), 1)

    # Massive score: prefer tradable IV regime (not too dead, not insane).
    massive_score = 100.0 * _sigmoid((iv_avg - 0.25) * 5.0) * (1.0 - _sigmoid((iv_avg - 0.90) * 10.0))

    return underlying, call_iv, put_iv, massive_score, call_details, put_details


def build_candidates(
    uw: UnusualWhalesClient,
    massive: MassiveClient,
    *,
    min_premium: float,
    top: int,
    massive_top: int,
) -> List[Candidate]:
    """Create ranked candidates from UW whale trades, enrich top subset with Massive."""

    whale_trades = uw.get_whale_trades(min_premium=min_premium)

    by_ticker: Dict[str, List[Dict[str, Any]]] = defaultdict(list)
    for t in whale_trades:
        ticker = _parse_uw_ticker(t)
        if not ticker:
            continue
        by_ticker[ticker].append(t)

    raw: List[Candidate] = []
    for ticker, trades in by_ticker.items():
        total_premium, bull_p, bear_p, net_p, bias, flow_score = score_flow(trades)
        raw.append(
            Candidate(
                ticker=ticker,
                total_premium=total_premium,
                trades=len(trades),
                bullish_premium=bull_p,
                bearish_premium=bear_p,
                net_premium=net_p,
                flow_bias=bias,
                flow_score=flow_score,
            )
        )

    raw.sort(key=lambda c: (c.flow_score, c.total_premium), reverse=True)
    raw = raw[:top]

    # Enrich only a small subset with Massive to keep costs/latency down.
    for cand in raw[:massive_top]:
        underlying, call_iv, put_iv, massive_score, call_details, put_details = score_massive(
            massive, cand.ticker
        )
        cand.massive_underlying = underlying
        cand.massive_0p30_call_iv = call_iv
        cand.massive_0p30_put_iv = put_iv

        cand.massive_iv_contract_selection = "ATM_BY_STRIKE"
        cand.massive_iv_contract_details = {
            "call": call_details,
            "put": put_details,
        }

        cand.massive_score = massive_score

        # Total score blends flow + massive.
        if massive_score is None:
            cand.total_score = cand.flow_score
        else:
            cand.total_score = 0.75 * cand.flow_score + 0.25 * massive_score

    # For non-enriched, total_score=flow_score
    for cand in raw[massive_top:]:
        cand.total_score = cand.flow_score

    raw.sort(key=lambda c: (c.total_score or 0.0, c.flow_score, c.total_premium), reverse=True)
    return raw


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--min-premium", type=float, default=200_000)
    parser.add_argument("--top", type=int, default=10)
    parser.add_argument("--massive-top", type=int, default=4)
    parser.add_argument("--out", type=str, default="")
    args = parser.parse_args()

    uw = UnusualWhalesClient(config.unusual_whales_api_key)
    massive = MassiveClient(config.massive_api_key)

    candidates = build_candidates(
        uw,
        massive,
        min_premium=args.min_premium,
        top=args.top,
        massive_top=args.massive_top,
    )

    payload = {
        "generated_at": datetime.now().isoformat(timespec="seconds"),
        "min_premium": args.min_premium,
        "top": args.top,
        "massive_top": args.massive_top,
        "candidates": [cand.__dict__ for cand in candidates],
    }

    if args.out:
        out_path = Path(args.out)
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(json.dumps(payload, indent=2, sort_keys=True))
    else:
        print(json.dumps(payload, indent=2, sort_keys=True))

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
