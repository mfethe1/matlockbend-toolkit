"""
ORACLE — Quantitative Analysis Agent

Role: Takes SCOUT signals + ATLAS market data → runs quantitative scoring →
produces AnalysisReport with conviction score, recommended structure,
entry/exit targets, and position size.

Paper-trading safe: pure analysis, no execution.
"""
from __future__ import annotations

import json
import sys
import math
from datetime import datetime, timezone, date
from pathlib import Path
from typing import Any

_TRADING = Path(__file__).parent.parent.parent / "trading"
sys.path.insert(0, str(_TRADING))

from shared.config import (  # type: ignore
    ORATS_API_KEY, MIN_CONVICTION_SCORE, MAX_POSITION_SIZE_USD
)


def _safe_float(v: Any, default: float = 0.0) -> float:
    if v is None:
        return default
    try:
        return float(v)
    except (TypeError, ValueError):
        return default


class AnalysisReport:
    def __init__(self, ticker: str, signal: dict):
        self.ticker = ticker
        self.signal = signal
        self.timestamp = datetime.now(timezone.utc).isoformat()

        # Filled by ORACLE
        self.conviction: float = 0.0
        self.recommended_structure: str = ""   # e.g. "BULL_CALL_SPREAD"
        self.entry_target: float = 0.0
        self.stop_loss: float = 0.0
        self.profit_target: float = 0.0
        self.position_size_usd: float = 0.0
        self.iv_rank: float = 0.0
        self.regime: str = ""                  # BULL/BEAR/NEUTRAL/HIGH_VOL
        self.notes: list[str] = []
        self.approved_for_review: bool = False

    def to_dict(self) -> dict:
        return self.__dict__


class OracleAgent:
    """Quantitative analysis engine."""

    def __init__(self):
        self._iv_cache: dict[str, float] = {}

    # ── Regime detection ─────────────────────────────────────────

    def _detect_regime(self, iv_rank: float, price_trend: str = "UNKNOWN") -> str:
        """Simple regime from IV rank."""
        if iv_rank > 70:
            return "HIGH_VOL"        # sell premium
        elif iv_rank < 30:
            return "LOW_VOL"         # buy premium
        elif price_trend == "BULL":
            return "BULL"
        elif price_trend == "BEAR":
            return "BEAR"
        return "NEUTRAL"

    def _recommend_structure(self, direction: str, regime: str) -> str:
        """Map signal direction + regime to optimal options structure."""
        matrix = {
            ("CALL", "BULL"):     "BULL_CALL_SPREAD",
            ("CALL", "LOW_VOL"):  "LONG_CALL",
            ("CALL", "HIGH_VOL"): "BULL_PUT_SPREAD",   # sell put spread on bull flow
            ("CALL", "NEUTRAL"):  "BULL_CALL_SPREAD",
            ("PUT",  "BEAR"):     "BEAR_PUT_SPREAD",
            ("PUT",  "HIGH_VOL"): "BEAR_CALL_SPREAD",  # sell call spread on bear flow
            ("PUT",  "LOW_VOL"):  "LONG_PUT",
            ("PUT",  "NEUTRAL"):  "BEAR_PUT_SPREAD",
        }
        return matrix.get((direction, regime), "VERTICAL_SPREAD")

    # ── Position sizing ──────────────────────────────────────────

    def _kelly_position(self, conviction: float, max_usd: float) -> float:
        """Fractional Kelly sizing. Never exceed MAX_POSITION_SIZE_USD."""
        # Kelly fraction = conviction - (1 - conviction) / win_loss_ratio
        # Assume 1:1.5 win/loss ratio as baseline for options spreads
        win_loss = 1.5
        kelly_f = conviction - (1 - conviction) / win_loss
        kelly_f = max(0.0, min(kelly_f, 0.25))  # cap at 25%
        raw = max_usd * kelly_f
        return round(min(raw, MAX_POSITION_SIZE_USD), 2)

    # ── Entry / exit calculation ─────────────────────────────────

    def _compute_entry_exit(self, current_price: float, direction: str,
                            conviction: float) -> tuple[float, float, float]:
        """
        Returns (entry_target, stop_loss, profit_target).
        Simple ATR-proxy: 1.5% stop, 3% target for equities.
        For options, these are rough premium targets.
        """
        atr_pct = 0.015  # 1.5% baseline
        if direction == "CALL":
            entry  = current_price
            stop   = round(current_price * (1 - atr_pct * (2 - conviction)), 2)
            target = round(current_price * (1 + atr_pct * 2 * conviction * 1.5), 2)
        else:
            entry  = current_price
            stop   = round(current_price * (1 + atr_pct * (2 - conviction)), 2)
            target = round(current_price * (1 - atr_pct * 2 * conviction * 1.5), 2)
        return entry, stop, target

    # ── Main analysis ─────────────────────────────────────────────

    def analyze(self, signal: dict, current_price: float = 0.0,
                iv_rank: float = 50.0) -> AnalysisReport:
        """
        Core analysis pipeline.
        signal: candidate dict from ScoutAgent
        current_price: underlying spot from AtlasAgent or fallback
        iv_rank: from ORATS or estimated
        """
        ticker    = signal.get("ticker", "UNKNOWN")
        direction = signal.get("direction", "UNKNOWN")
        scout_conviction = _safe_float(signal.get("conviction"), 0.0)

        report = AnalysisReport(ticker, signal)
        report.iv_rank = iv_rank
        report.regime  = self._detect_regime(iv_rank)

        # Composite conviction: blend scout signal + IV environment fit
        iv_bonus = 0.1 if (
            (direction == "CALL" and iv_rank < 50) or
            (direction == "PUT"  and iv_rank > 50)
        ) else 0.0
        report.conviction = min(round(scout_conviction + iv_bonus, 3), 1.0)

        report.recommended_structure = self._recommend_structure(direction, report.regime)
        report.position_size_usd = self._kelly_position(report.conviction, MAX_POSITION_SIZE_USD)

        if current_price > 0:
            e, sl, pt = self._compute_entry_exit(current_price, direction, report.conviction)
            report.entry_target  = e
            report.stop_loss     = sl
            report.profit_target = pt

        report.notes.append(f"Regime: {report.regime}, IV rank: {iv_rank:.1f}")
        report.notes.append(f"Structure: {report.recommended_structure}")
        report.notes.append(f"Scout conviction: {scout_conviction:.2f} → final: {report.conviction:.2f}")

        # Gate for SENTINEL
        report.approved_for_review = report.conviction >= MIN_CONVICTION_SCORE

        return report

    def batch_analyze(self, signals: list[dict]) -> list[AnalysisReport]:
        """Analyze a list of SCOUT candidates. Returns sorted by conviction."""
        reports = []
        for s in signals:
            # In production: call AtlasAgent for live price + ORATS for IV rank
            # For paper trading bootstrap: use placeholder price + 50th IV percentile
            r = self.analyze(s, current_price=100.0, iv_rank=50.0)
            reports.append(r)
        reports.sort(key=lambda x: x.conviction, reverse=True)
        return reports


if __name__ == "__main__":
    # Quick test with mock signal
    oracle = OracleAgent()
    mock_signal = {
        "ticker": "SPY",
        "direction": "CALL",
        "conviction": 0.75,
        "premium": 500000,
        "has_sweep": True,
        "has_floor": False,
    }
    report = oracle.analyze(mock_signal, current_price=575.0, iv_rank=35.0)
    print(json.dumps(report.to_dict(), indent=2, default=str))
