"""UnusualWhales flow -> candidate scoring (toolstack-lab experiment)

Goal
- Pull recent UW flow alerts (whale-ish trades)
- Aggregate per ticker into a compact feature vector
- Produce a ranked list of "candidates" for deeper chain/structure selection

This is intentionally heuristic + lightweight (no ML) so it can run hourly.

Usage
  python -m trading.experiments.uw_flow_candidate_scoring --min-premium 50000 --limit 200

Env
  UNUSUAL_WHALES_API_KEY (optional; defaults to key in TOOLS.md for local experimentation)

Outputs
  - Prints ranked tickers + features
  - Optionally writes JSON/MD if --out-dir is provided

Notes
- UW payload fields vary across API versions. This script does best-effort parsing.
"""

from __future__ import annotations

import argparse
import json
import math
import os
from dataclasses import dataclass, asdict
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Tuple

from trading.unusual_whales import UnusualWhalesClient, _to_float


def _now_stamp() -> str:
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


def _safe_upper(v: Any) -> str:
    if v is None:
        return ""
    return str(v).upper().strip()


def _first(*vals: Any, default: Any = None) -> Any:
    for v in vals:
        if v is not None and v != "":
            return v
    return default


@dataclass
class TickerAgg:
    ticker: str
    trades: int = 0
    total_premium: float = 0.0
    total_notional: float = 0.0
    ask_side_prem: float = 0.0
    bid_side_prem: float = 0.0
    calls: int = 0
    puts: int = 0
    sweeps: int = 0
    avg_dte: float = 0.0
    avg_otm_pct: float = 0.0

    def add(self, trade: Dict[str, Any]):
        self.trades += 1

        premium = _to_float(_first(trade.get("total_premium"), trade.get("premium"), default=0.0))
        notional = _to_float(_first(trade.get("notional"), trade.get("total_notional"), default=0.0))
        self.total_premium += premium
        self.total_notional += notional

        self.ask_side_prem += _to_float(_first(trade.get("total_ask_side_prem"), trade.get("ask_side_prem"), default=0.0))
        self.bid_side_prem += _to_float(_first(trade.get("total_bid_side_prem"), trade.get("bid_side_prem"), default=0.0))

        opt_type = _safe_upper(_first(trade.get("type"), trade.get("option_type"), default=""))
        if opt_type == "CALL":
            self.calls += 1
        elif opt_type == "PUT":
            self.puts += 1

        # Sweep indicator is inconsistent across payloads
        is_sweep = trade.get("has_sweep")
        if is_sweep is None:
            is_sweep = trade.get("is_sweep")
        if bool(is_sweep):
            self.sweeps += 1

        # DTE and OTM% fields vary; keep simple averages if present
        dte = _to_float(_first(trade.get("dte"), trade.get("days_to_expiration"), default=0.0))
        otm_pct = _to_float(_first(trade.get("otm_percent"), trade.get("otm_pct"), default=0.0))

        # Incremental mean (avoid storing all values)
        n = self.trades
        self.avg_dte += (dte - self.avg_dte) / n
        self.avg_otm_pct += (otm_pct - self.avg_otm_pct) / n


def score_agg(a: TickerAgg) -> Tuple[float, Dict[str, float]]:
    """Return (score, components). Higher is "more interesting".

    Components are designed to be interpretable:
    - premium: total premium, log-scaled
    - directionality: imbalance between ask/bid-side premium (0..1)
    - concentration: dominance of calls vs puts (0..1)
    - sweeps: sweep share (0..1)
    - recency-ish: preference for nearer DTE (weak)
    """

    prem = max(a.total_premium, 0.0)
    premium_component = math.log10(1.0 + prem)  # 0..~6+ (for $1M)

    denom = max(a.ask_side_prem + a.bid_side_prem, 1.0)
    imbalance = abs(a.ask_side_prem - a.bid_side_prem) / denom  # 0..1

    total_opts = max(a.calls + a.puts, 1)
    call_dom = a.calls / total_opts
    put_dom = a.puts / total_opts
    concentration = max(call_dom, put_dom)  # 0.5..1

    sweep_share = a.sweeps / max(a.trades, 1)  # 0..1

    # Preference for nearer expiries (but don't over-index)
    # Map DTE to (0..1] where 0DTE ~1, 30DTE ~0.5, 90DTE ~0.25
    dte = max(a.avg_dte, 0.0)
    dte_pref = 1.0 / (1.0 + dte / 30.0)

    # Weighted sum (tunable)
    score = (
        2.0 * premium_component
        + 1.0 * imbalance
        + 0.5 * (concentration - 0.5) * 2.0  # normalize to 0..1
        + 0.5 * sweep_share
        + 0.25 * dte_pref
    )

    components = {
        "premium_log10": premium_component,
        "imbalance": imbalance,
        "concentration": concentration,
        "sweep_share": sweep_share,
        "dte_pref": dte_pref,
    }

    return score, components


def build_candidates(flow: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    aggs: Dict[str, TickerAgg] = {}

    for t in flow:
        ticker = _safe_upper(_first(t.get("ticker"), t.get("ticker_symbol"), t.get("symbol"), default=""))
        if not ticker:
            continue
        a = aggs.get(ticker)
        if a is None:
            a = TickerAgg(ticker=ticker)
            aggs[ticker] = a
        a.add(t)

    rows: List[Dict[str, Any]] = []
    for ticker, a in aggs.items():
        score, comp = score_agg(a)
        row = {
            "ticker": ticker,
            "score": score,
            **asdict(a),
            "components": comp,
            "bias": "CALL" if a.calls >= a.puts else "PUT",
        }
        rows.append(row)

    rows.sort(key=lambda r: r["score"], reverse=True)
    return rows


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--min-premium", type=float, default=50_000)
    ap.add_argument("--limit", type=int, default=200, help="API limit for flow-alerts call")
    ap.add_argument("--top", type=int, default=15)
    ap.add_argument("--out-dir", type=str, default="", help="If set, write candidates.json + candidates.md")
    args = ap.parse_args()

    api_key = os.getenv("UNUSUAL_WHALES_API_KEY", "86bbd090-a255-48dd-b70d-1dce74280e5a")
    client = UnusualWhalesClient(api_key=api_key)

    flow = client.get_whale_trades(min_premium=args.min_premium)
    # Whale endpoint uses fixed limit=100 in client; also allow direct endpoint by requesting more via get_options_flow.
    # For now we accept what we have and rank it.

    candidates = build_candidates(flow)

    print(f"[{_now_stamp()}] UW whale trades: {len(flow)} | unique tickers: {len(candidates)}")
    for r in candidates[: args.top]:
        comp = r["components"]
        print(
            f"{r['ticker']:6s} score={r['score']:.3f} trades={r['trades']:3d} prem=${r['total_premium']:,.0f} "
            f"askBidImb={comp['imbalance']:.2f} sweep={comp['sweep_share']:.2f} bias={r['bias']} avgDTE={r['avg_dte']:.1f}"
        )

    out_dir = args.out_dir.strip()
    if out_dir:
        p = Path(out_dir)
        p.mkdir(parents=True, exist_ok=True)

        (p / "candidates.json").write_text(json.dumps({"generated_at": _now_stamp(), "rows": candidates}, indent=2))

        lines = [
            f"# UW Flow Candidate Scoring\n\n",
            f"Generated: {_now_stamp()}\n",
            f"Input: whale trades (min_premium={args.min_premium:,.0f}) via /option-trades/flow-alerts\n\n",
            "## Top Candidates\n\n",
        ]
        for r in candidates[: args.top]:
            comp = r["components"]
            lines.append(
                f"- **{r['ticker']}** score={r['score']:.3f} | trades={r['trades']} | prem=${r['total_premium']:,.0f} | "
                f"imbalance={comp['imbalance']:.2f} | sweep={comp['sweep_share']:.2f} | bias={r['bias']} | avgDTE={r['avg_dte']:.1f}\n"
            )
        (p / "candidates.md").write_text("".join(lines))


if __name__ == "__main__":
    main()
