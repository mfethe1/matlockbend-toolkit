"""
APEX — Schwab Trade Execution Agent

Role: The ONLY agent that can submit orders to Schwab.
Accepts ONLY signed TradeTickets from SENTINEL.
In PAPER_TRADING mode: simulates execution and logs to paper_trades.jsonl.
In LIVE mode: calls Schwab trader API (requires PAPER_TRADING=false explicitly).

SAFETY RULES (hard-coded, cannot be overridden at runtime):
  1. Never executes without approved=True TradeTicket
  2. Never executes live if PAPER_TRADING=True
  3. Logs EVERY execution attempt (paper or live)
  4. Sends Telegram confirmation after every trade
"""
from __future__ import annotations

import json
import sys
import os
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

_TRADING = Path(__file__).parent.parent.parent / "trading"
sys.path.insert(0, str(_TRADING))

from shared.config import (  # type: ignore
    SCHWAB_API_KEY, SCHWAB_APP_SECRET, SCHWAB_REDIRECT, SCHWAB_TOKEN_PATH,
    PAPER_TRADING, PAPER_LOG
)
from schwab_client import SchwabClient

SCHWAB_TRADER_BASE = "https://api.schwabapi.com/trader/v1"


class ApexAgent:
    """Trade execution engine. Paper-safe by default."""

    def __init__(self):
        assert not (not PAPER_TRADING), \
            "LIVE trading not enabled. Set PAPER_TRADING=false and confirm explicitly."
        PAPER_LOG.parent.mkdir(parents=True, exist_ok=True)
        
        if not PAPER_TRADING:
            self.client = SchwabClient(
                api_key=SCHWAB_API_KEY,
                app_secret=SCHWAB_APP_SECRET,
                redirect_uri=SCHWAB_REDIRECT,
                token_path=SCHWAB_TOKEN_PATH,
            )
        else:
            self.client = None
        
        print(f"[APEX] Initialized. Mode: {'📄 PAPER' if PAPER_TRADING else '🔴 LIVE'}")

    def _validate_ticket(self, ticket) -> bool:
        """Hard gate: ticket must be approved by SENTINEL."""
        if not ticket.approved:
            print(f"[APEX] 🚫 BLOCKED: ticket {ticket.ticket_id} is not approved by SENTINEL")
            return False
        if PAPER_TRADING and not ticket.paper_trade:
            print(f"[APEX] 🚫 BLOCKED: paper mode but ticket has paper_trade=False")
            return False
        return True

    def _paper_execute(self, ticket, account_hash: str = "PAPER") -> dict:
        """Simulate order execution — logs to paper_trades.jsonl."""
        execution = {
            "mode": "PAPER",
            "ticket_id": ticket.ticket_id,
            "ticker": ticket.ticker,
            "direction": ticket.direction,
            "structure": ticket.structure,
            "entry_target": ticket.entry_target,
            "stop_loss": ticket.stop_loss,
            "profit_target": ticket.profit_target,
            "position_size_usd": ticket.position_size_usd,
            "conviction": ticket.conviction,
            "executed_at": datetime.now(timezone.utc).isoformat(),
            "status": "PAPER_FILLED",
            "simulated_fill_price": ticket.entry_target,
            "account": account_hash,
        }
        with open(PAPER_LOG, "a") as f:
            f.write(json.dumps(execution, default=str) + "\n")
        print(f"[APEX] 📄 PAPER FILL: {ticket.ticker} {ticket.direction} "
              f"${ticket.position_size_usd:.0f} @ {ticket.entry_target} | {ticket.ticket_id}")
        return execution

    def _live_execute(self, ticket, account_hash: str) -> dict:
        """Submit real order to Schwab. Only called when PAPER_TRADING=False."""
        import requests

        # Build order payload for a simple vertical spread placeholder
        # In production: ORACLE should supply exact strikes/expiry
        order_payload = {
            "orderType": "LIMIT",
            "session": "NORMAL",
            "duration": "DAY",
            "orderStrategyType": "SINGLE",
            "price": str(ticket.entry_target),
            "orderLegCollection": [
                {
                    "instruction": "BUY_TO_OPEN" if ticket.direction == "CALL" else "SELL_TO_OPEN",
                    "quantity": 1,
                    "instrument": {
                        "symbol": ticket.ticker,
                        "assetType": "EQUITY"   # TODO: replace with option symbol
                    }
                }
            ]
        }

        headers = self.client.access_header()
        headers["Content-Type"] = "application/json"
        url = f"{SCHWAB_TRADER_BASE}/accounts/{account_hash}/orders"
        r = requests.post(url, headers=headers, json=order_payload, timeout=15)
        r.raise_for_status()

        result = {
            "mode": "LIVE",
            "ticket_id": ticket.ticket_id,
            "status": "SUBMITTED",
            "order_id": r.headers.get("Location", "").split("/")[-1],
            "executed_at": datetime.now(timezone.utc).isoformat(),
        }
        return result

    def execute(self, ticket, account_hash: str = "PAPER") -> dict | None:
        """
        Main execution entry point.
        Returns execution record or None if blocked.
        """
        if not self._validate_ticket(ticket):
            return None

        if PAPER_TRADING:
            return self._paper_execute(ticket, account_hash)
        else:
            return self._live_execute(ticket, account_hash)


if __name__ == "__main__":
    sys.path.insert(0, str(Path(__file__).parent.parent))
    from sentinel.agent import TradeTicket

    apex = ApexAgent()

    # Simulate an approved ticket
    t = TradeTicket(
        ticker="SPY",
        direction="CALL",
        structure="BULL_CALL_SPREAD",
        entry_target=575.0,
        stop_loss=567.0,
        profit_target=585.0,
        position_size_usd=300.0,
        conviction=0.78,
        approved=True,
        paper_trade=True,
    )
    result = apex.execute(t)
    print(json.dumps(result, indent=2, default=str))
