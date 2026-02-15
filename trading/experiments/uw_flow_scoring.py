"""UW Flow Scoring Experiment

Goal: turn UnusualWhales flow alerts into a lightweight, repeatable scoring artifact
suitable for feeding into later strike/structure selection.

Outputs:
- JSON: ranked tickers + features
- Markdown: short human-readable summary

This is intentionally small and dependency-free (no pandas).

Run:
  python -m trading.experiments.uw_flow_scoring --min-premium 50000 --top 12 --out /path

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

from trading.config import TradingConfig
from trading.unusual_whales import UnusualWhalesClient


@dataclass
class FlowCandidate:
    ticker: str
    whale_trade_count: int
    confirmation_score: float
    sentiment: str
    confidence: float
    net_premium: float
    bullish_volume: float
    bearish_volume: float
    total_trades_analyzed: int
    composite_score: float


def _now_iso() -> str:
    return datetime.now().astimezone().isoformat(timespec="seconds")


def _safe_ticker(raw: Any) -> str:
    if raw is None:
        return ""
    return str(raw).upper().strip()


def _composite_score(confirmation_score: float, whale_trade_count: int) -> float:
    # Keep it dead-simple and monotonic.
    # confirmation_score is already roughly 0-100.
    # Add a small bump for repeated whale prints.
    return float(confirmation_score + (math.log1p(max(0, whale_trade_count)) * 4.0))


def rank_from_whale_trades(
    client: UnusualWhalesClient,
    *,
    min_premium: float,
    top: int,
) -> Tuple[List[FlowCandidate], Dict[str, Any]]:
    whale_trades = client.get_whale_trades(min_premium=min_premium)

    counts: Dict[str, int] = {}
    for t in whale_trades:
        ticker = _safe_ticker(t.get("ticker") or t.get("ticker_symbol") or t.get("symbol"))
        if not ticker:
            continue
        counts[ticker] = counts.get(ticker, 0) + 1

    ranked = sorted(counts.items(), key=lambda kv: kv[1], reverse=True)[: max(1, top)]

    out: List[FlowCandidate] = []
    for ticker, trade_count in ranked:
        sentiment = client.analyze_flow_sentiment(ticker)
        score = float(client.get_confirmation_score(ticker))
        composite = _composite_score(score, trade_count)
        out.append(
            FlowCandidate(
                ticker=ticker,
                whale_trade_count=int(trade_count),
                confirmation_score=round(score, 2),
                sentiment=str(sentiment.get("sentiment", "NEUTRAL")),
                confidence=round(float(sentiment.get("confidence", 0.0)), 4),
                net_premium=round(float(sentiment.get("net_premium", 0.0)), 2),
                bullish_volume=round(float(sentiment.get("bullish_volume", 0.0)), 2),
                bearish_volume=round(float(sentiment.get("bearish_volume", 0.0)), 2),
                total_trades_analyzed=int(sentiment.get("total_trades", 0) or 0),
                composite_score=round(float(composite), 2),
            )
        )

    out.sort(key=lambda c: c.composite_score, reverse=True)

    meta = {
        "generated_at": _now_iso(),
        "min_premium": min_premium,
        "top": top,
        "whale_trades_returned": len(whale_trades),
        "unique_tickers": len(counts),
    }

    return out, meta


def write_artifacts(
    candidates: List[FlowCandidate],
    meta: Dict[str, Any],
    *,
    out_dir: Path,
    tag: str,
):
    out_dir.mkdir(parents=True, exist_ok=True)

    json_path = out_dir / f"{tag}_uw_flow_scoring.json"
    md_path = out_dir / f"{tag}_uw_flow_scoring.md"

    payload = {
        "meta": meta,
        "candidates": [asdict(c) for c in candidates],
    }

    json_path.write_text(json.dumps(payload, indent=2, sort_keys=True) + "\n")

    lines = []
    lines.append(f"# UW Flow Scoring (Experiment) — {tag}")
    lines.append("")
    lines.append(f"Generated: `{meta['generated_at']}`")
    lines.append(f"Params: min_premium=${meta['min_premium']:,} | top={meta['top']}")
    lines.append(f"Whale trades fetched: {meta['whale_trades_returned']} | Unique tickers: {meta['unique_tickers']}")
    lines.append("")

    if not candidates:
        lines.append("No candidates returned (API empty or error).")
    else:
        lines.append("## Ranked candidates")
        lines.append("")
        for i, c in enumerate(candidates, 1):
            lines.append(
                f"{i}. **{c.ticker}** | composite={c.composite_score} | confirm={c.confirmation_score} | whale_ct={c.whale_trade_count} | sentiment={c.sentiment} (conf={c.confidence}) | net_prem={c.net_premium}"
            )

        lines.append("")
        lines.append("## Notes")
        lines.append("- `confirmation_score` comes from `UnusualWhalesClient.get_confirmation_score()`.")
        lines.append("- `composite_score = confirmation_score + 4*log1p(whale_trade_count)` (simple bump for repeated prints).")
        lines.append("- This does *not* choose strikes/structures yet; it is meant to be an input to Massive chain selection next.")

    md_path.write_text("\n".join(lines) + "\n")

    return str(md_path), str(json_path)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--min-premium", type=float, default=50000)
    ap.add_argument("--top", type=int, default=12)
    ap.add_argument("--out", type=str, required=True)
    ap.add_argument(
        "--tag",
        type=str,
        default=None,
        help="Prefix for artifact filenames (e.g., 2100). Defaults to HH00.",
    )

    args = ap.parse_args()

    tag = args.tag or datetime.now().strftime("%H00")
    out_dir = Path(args.out).expanduser().resolve()

    cfg = TradingConfig()
    client = UnusualWhalesClient(api_key=cfg.unusual_whales_api_key)

    candidates, meta = rank_from_whale_trades(client, min_premium=args.min_premium, top=args.top)

    md_path, json_path = write_artifacts(candidates, meta, out_dir=out_dir, tag=tag)

    # Best-effort: flush http metrics if enabled.
    try:
        client.flush_metrics()
    except Exception:
        pass

    print(f"Wrote: {md_path}")
    print(f"Wrote: {json_path}")


if __name__ == "__main__":
    main()
