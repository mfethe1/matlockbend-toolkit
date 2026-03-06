"""
SCOUT — Unusual Whales + Firecrawl Signal Intelligence Agent

Role: Inbound signal discovery. Scans options flow, dark pool, whale trades
and returns ranked candidates for ORACLE to analyze.

Paper-trading safe: read-only, never touches execution.
"""
from __future__ import annotations

import json
import sys
import os
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

# Add trading/ to path for existing clients
_TRADING = Path(__file__).parent.parent.parent / "trading"
sys.path.insert(0, str(_TRADING))

from shared.config import UW_API_KEY, MIN_CONVICTION_SCORE, SIGNAL_LOG  # noqa: E402  # type: ignore
from unusual_whales import UnusualWhalesClient  # noqa: E402


class ScoutAgent:
    """Unusual Whales signal scanner."""

    def __init__(self):
        assert UW_API_KEY, "UNUSUAL_WHALES_API_KEY not set — check trading/.env"
        self.uw = UnusualWhalesClient(api_key=UW_API_KEY)
        SIGNAL_LOG.parent.mkdir(parents=True, exist_ok=True)

    # ── helpers ──────────────────────────────────────────────────

    def _score_trade(self, trade: dict) -> float:
        """Heuristic conviction score 0..1 from UW whale-trade payload."""
        score = 0.0
        # Large premium = bullish signal quality
        premium = float(trade.get("total_premium") or trade.get("premium") or 0)
        if premium > 1_000_000:
            score += 0.35
        elif premium > 500_000:
            score += 0.20
        elif premium > 100_000:
            score += 0.10

        # Sweep = aggressive directional bet
        if trade.get("has_sweep"):
            score += 0.20

        # Vol/OI ratio > 1 = unusual activity
        vol_oi = float(trade.get("volume_oi_ratio") or 0)
        if vol_oi > 5:
            score += 0.25
        elif vol_oi > 2:
            score += 0.12

        # Floor trade = institutional
        if trade.get("has_floor"):
            score += 0.20

        return min(score, 1.0)

    # ── public API ───────────────────────────────────────────────

    def run_sweep(self, min_premium: float = 100_000, top_n: int = 10) -> list[dict]:
        """
        Full signal sweep. Returns top_n candidates sorted by conviction score.
        Each candidate has: ticker, direction, conviction, raw trade, timestamp.
        """
        print("[SCOUT] Running whale-trade sweep …")
        trades = self.uw.get_whale_trades(min_premium=min_premium)
        print(f"[SCOUT] Raw trades fetched: {len(trades)}")

        candidates: list[dict] = []
        for t in trades:
            score = self._score_trade(t)
            if score < MIN_CONVICTION_SCORE:
                continue
            ticker = t.get("ticker") or t.get("symbol") or "UNKNOWN"
            direction = "CALL" if str(t.get("put_call", "")).upper() == "C" else "PUT" \
                if str(t.get("put_call", "")).upper() == "P" else "UNKNOWN"
            candidates.append({
                "ticker": ticker,
                "direction": direction,
                "conviction": round(score, 3),
                "premium": t.get("total_premium") or t.get("premium"),
                "has_sweep": t.get("has_sweep"),
                "has_floor": t.get("has_floor"),
                "volume_oi_ratio": t.get("volume_oi_ratio"),
                "raw": t,
                "source": "unusual_whales_whale_trades",
                "scanned_at": datetime.now(timezone.utc).isoformat(),
            })

        candidates.sort(key=lambda x: x["conviction"], reverse=True)
        top = candidates[:top_n]
        print(f"[SCOUT] Candidates above conviction {MIN_CONVICTION_SCORE}: {len(candidates)} → top {top_n}")

        # Log to file
        with open(SIGNAL_LOG, "a") as f:
            for c in top:
                f.write(json.dumps(c, default=str) + "\n")

        return top

    def get_flow_for_ticker(self, ticker: str, limit: int = 20) -> list[dict]:
        """Targeted options flow for a specific ticker."""
        return self.uw.get_options_flow(ticker, limit=limit)

    def sentiment_check(self, ticker: str) -> dict:
        """Quick sentiment pulse on a ticker from UW analysis."""
        return self.uw.analyze_flow_sentiment(ticker)


if __name__ == "__main__":
    agent = ScoutAgent()
    results = agent.run_sweep(min_premium=100_000, top_n=10)
    print(f"\n{'─'*60}")
    print(f"{'SCOUT TOP SIGNALS':^60}")
    print(f"{'─'*60}")
    for i, c in enumerate(results, 1):
        print(f"{i:2}. {c['ticker']:<8} {c['direction']:<5} conviction={c['conviction']:.2f}  "
              f"sweep={c['has_sweep']}  floor={c['has_floor']}")
