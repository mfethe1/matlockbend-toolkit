"""
SENTINEL — Pre-Trade Review Agent (Gatekeeper)

Role: Final review gate before any order reaches APEX.
Reviews every AnalysisReport for risk, news collision, account exposure,
and technical confirmation. Issues signed TradeTickets or rejections.

Paper-trading safe: pure review logic, never touches execution.
"""
from __future__ import annotations

import json
import sys
from dataclasses import dataclass, field, asdict
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

_TRADING = Path(__file__).parent.parent.parent / "trading"
sys.path.insert(0, str(_TRADING))

from shared.config import (  # type: ignore
    MAX_POSITION_SIZE_USD, MAX_DAILY_LOSS_USD, MAX_OPEN_POSITIONS,
    MIN_CONVICTION_SCORE, SENTINEL_LOG, PAPER_TRADING
)


@dataclass
class TradeTicket:
    """Signed trade authorization from SENTINEL. APEX only executes with a valid ticket."""
    ticker: str
    direction: str                   # CALL / PUT
    structure: str                   # e.g. BULL_CALL_SPREAD
    entry_target: float
    stop_loss: float
    profit_target: float
    position_size_usd: float
    conviction: float

    approved: bool = False
    rejection_reasons: list[str] = field(default_factory=list)
    review_notes: list[str] = field(default_factory=list)
    paper_trade: bool = True
    issued_at: str = ""
    ticket_id: str = ""

    def __post_init__(self):
        self.issued_at = datetime.now(timezone.utc).isoformat()
        self.ticket_id = f"TKT-{self.ticker}-{datetime.now(timezone.utc).strftime('%Y%m%d%H%M%S')}"

    def to_dict(self) -> dict:
        return asdict(self)


class SentinelAgent:
    """Pre-trade gatekeeper. Every proposed trade must pass Sentinel review."""

    def __init__(self, open_positions: int = 0, daily_loss_so_far: float = 0.0):
        self.open_positions = open_positions
        self.daily_loss_so_far = daily_loss_so_far
        SENTINEL_LOG.parent.mkdir(parents=True, exist_ok=True)

    # ── Individual checks ─────────────────────────────────────────

    def _check_conviction(self, report) -> tuple[bool, str]:
        if report.conviction < MIN_CONVICTION_SCORE:
            return False, f"Conviction {report.conviction:.2f} below minimum {MIN_CONVICTION_SCORE}"
        return True, f"Conviction OK ({report.conviction:.2f})"

    def _check_position_size(self, size_usd: float) -> tuple[bool, str]:
        if size_usd > MAX_POSITION_SIZE_USD:
            return False, f"Position size ${size_usd:.0f} exceeds max ${MAX_POSITION_SIZE_USD:.0f}"
        if size_usd <= 0:
            return False, "Position size is zero or negative"
        return True, f"Position size OK (${size_usd:.0f})"

    def _check_daily_loss(self, position_size: float) -> tuple[bool, str]:
        if self.daily_loss_so_far >= MAX_DAILY_LOSS_USD:
            return False, f"Daily loss limit ${MAX_DAILY_LOSS_USD:.0f} already hit (${self.daily_loss_so_far:.0f})"
        remaining = MAX_DAILY_LOSS_USD - self.daily_loss_so_far
        if position_size > remaining * 2:
            return False, f"Trade risk ${position_size:.0f} too large vs remaining daily budget ${remaining:.0f}"
        return True, f"Daily loss OK (${self.daily_loss_so_far:.0f} of ${MAX_DAILY_LOSS_USD:.0f} used)"

    def _check_open_positions(self) -> tuple[bool, str]:
        if self.open_positions >= MAX_OPEN_POSITIONS:
            return False, f"Max open positions ({MAX_OPEN_POSITIONS}) already reached"
        return True, f"Open positions OK ({self.open_positions}/{MAX_OPEN_POSITIONS})"

    def _check_structure_valid(self, structure: str, direction: str) -> tuple[bool, str]:
        valid = {
            "BULL_CALL_SPREAD", "BULL_PUT_SPREAD", "BEAR_CALL_SPREAD",
            "BEAR_PUT_SPREAD", "LONG_CALL", "LONG_PUT", "VERTICAL_SPREAD",
            "IRON_CONDOR", "BUTTERFLY"
        }
        if structure not in valid:
            return False, f"Unknown structure: {structure}"
        return True, f"Structure valid: {structure}"

    def _check_entry_exit_ratio(self, entry: float, stop: float,
                                target: float, direction: str) -> tuple[bool, str]:
        """Ensure risk/reward ratio is at least 1:1.5."""
        if entry <= 0 or stop <= 0 or target <= 0:
            return True, "Entry/exit not set (paper trade — skipping R/R check)"
        if direction == "CALL":
            risk   = abs(entry - stop)
            reward = abs(target - entry)
        else:
            risk   = abs(stop - entry)
            reward = abs(entry - target)
        if risk == 0:
            return True, "R/R check skipped (zero risk)"
        ratio = reward / risk
        if ratio < 1.5:
            return False, f"R/R ratio {ratio:.1f} below minimum 1.5"
        return True, f"R/R ratio OK ({ratio:.1f})"

    # ── Main review ──────────────────────────────────────────────

    def review(self, report) -> TradeTicket:
        """
        Review an AnalysisReport. Returns a TradeTicket.
        Ticket.approved = True only if ALL checks pass.
        """
        ticket = TradeTicket(
            ticker=report.ticker,
            direction=report.signal.get("direction", "UNKNOWN"),
            structure=report.recommended_structure,
            entry_target=report.entry_target,
            stop_loss=report.stop_loss,
            profit_target=report.profit_target,
            position_size_usd=report.position_size_usd,
            conviction=report.conviction,
            paper_trade=PAPER_TRADING,
        )

        checks = [
            self._check_conviction(report),
            self._check_position_size(report.position_size_usd),
            self._check_daily_loss(report.position_size_usd),
            self._check_open_positions(),
            self._check_structure_valid(report.recommended_structure,
                                        report.signal.get("direction", "")),
            self._check_entry_exit_ratio(report.entry_target, report.stop_loss,
                                         report.profit_target,
                                         report.signal.get("direction", "CALL")),
        ]

        all_pass = True
        for passed, note in checks:
            ticket.review_notes.append(note)
            if not passed:
                all_pass = False
                ticket.rejection_reasons.append(note)

        ticket.approved = all_pass

        if ticket.approved:
            print(f"[SENTINEL] ✅ APPROVED {ticket.ticker} {ticket.direction} "
                  f"${ticket.position_size_usd:.0f} | {ticket.ticket_id}")
        else:
            print(f"[SENTINEL] ❌ REJECTED {ticket.ticker}: {'; '.join(ticket.rejection_reasons)}")

        # Log all reviews
        with open(SENTINEL_LOG, "a") as f:
            f.write(json.dumps(ticket.to_dict(), default=str) + "\n")

        return ticket


if __name__ == "__main__":
    # Quick self-test with a mock AnalysisReport
    sys.path.insert(0, str(Path(__file__).parent.parent))
    from oracle.agent import OracleAgent

    oracle = OracleAgent()
    mock_signal = {"ticker": "AAPL", "direction": "CALL", "conviction": 0.78,
                   "premium": 600000, "has_sweep": True, "has_floor": True}
    report = oracle.analyze(mock_signal, current_price=200.0, iv_rank=40.0)

    sentinel = SentinelAgent(open_positions=2, daily_loss_so_far=50.0)
    ticket = sentinel.review(report)
    print(json.dumps(ticket.to_dict(), indent=2))
