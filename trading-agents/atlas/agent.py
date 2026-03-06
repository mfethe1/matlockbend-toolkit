"""
ATLAS — Schwab Market Data Agent (READ ONLY)

Role: Pull account data, positions, option chains, quotes from Schwab API.
Never touches order endpoints. Feeds ORACLE and SENTINEL with clean snapshots.

Paper-trading safe: always read-only.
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
    SCHWAB_API_KEY, SCHWAB_APP_SECRET, SCHWAB_REDIRECT, SCHWAB_TOKEN_PATH
)
from schwab_client import SchwabClient


SCHWAB_MARKET_BASE = "https://api.schwabapi.com/marketdata/v1"
SCHWAB_TRADER_BASE = "https://api.schwabapi.com/trader/v1"


class AtlasAgent:
    """Schwab read-only data layer."""

    def __init__(self):
        self.client = SchwabClient(
            api_key=SCHWAB_API_KEY,
            app_secret=SCHWAB_APP_SECRET,
            redirect_uri=SCHWAB_REDIRECT,
            token_path=SCHWAB_TOKEN_PATH,
        )
        self._ensure_token()

    def _ensure_token(self):
        """Attempt token refresh; print re-auth URL if expired."""
        import requests
        try:
            tok = self.client.refresh_access_token()
            print("[ATLAS] Token refreshed OK, expires:", tok.get("expires_at"))
        except Exception as e:
            print(f"[ATLAS] ⚠️  Token refresh failed: {e}")
            print("[ATLAS] Re-auth needed. Open this URL in browser:")
            print(f"        {self.client.auth_url()}")
            print("[ATLAS] Then run: python atlas/agent.py --auth <redirected_url>")

    def _get(self, base: str, path: str, params: dict | None = None) -> Any:
        import requests
        headers = self.client.access_header()
        url = f"{base}{path}"
        r = requests.get(url, headers=headers, params=params or {}, timeout=15)
        r.raise_for_status()
        return r.json()

    # ── Account data ─────────────────────────────────────────────

    def get_accounts(self) -> list[dict]:
        """List all linked accounts with balances."""
        try:
            data = self._get(SCHWAB_TRADER_BASE, "/accounts?fields=positions")
            return data if isinstance(data, list) else [data]
        except Exception as e:
            print(f"[ATLAS] get_accounts error: {e}")
            return []

    def get_positions(self, account_hash: str) -> list[dict]:
        """All open positions for an account."""
        try:
            data = self._get(SCHWAB_TRADER_BASE, f"/accounts/{account_hash}?fields=positions")
            return data.get("securitiesAccount", {}).get("positions", [])
        except Exception as e:
            print(f"[ATLAS] get_positions error: {e}")
            return []

    def get_orders(self, account_hash: str, status: str = "WORKING") -> list[dict]:
        """Open/working orders for an account."""
        try:
            data = self._get(SCHWAB_TRADER_BASE, f"/accounts/{account_hash}/orders",
                             {"status": status, "maxResults": 50})
            return data if isinstance(data, list) else []
        except Exception as e:
            print(f"[ATLAS] get_orders error: {e}")
            return []

    # ── Market data ───────────────────────────────────────────────

    def get_quote(self, symbol: str) -> dict:
        """Real-time quote for equity or option symbol."""
        try:
            data = self._get(SCHWAB_MARKET_BASE, f"/quotes", {"symbols": symbol})
            return data.get(symbol, {})
        except Exception as e:
            print(f"[ATLAS] get_quote({symbol}) error: {e}")
            return {}

    def get_option_chain(self, symbol: str, expiration_type: str = "ALL",
                         strike_count: int = 10) -> dict:
        """Option chain with Greeks for a ticker."""
        try:
            return self._get(SCHWAB_MARKET_BASE, "/chains", {
                "symbol": symbol,
                "contractType": "ALL",
                "strikeCount": strike_count,
                "includeUnderlyingQuote": True,
                "strategy": "ANALYTICAL",
            })
        except Exception as e:
            print(f"[ATLAS] get_option_chain({symbol}) error: {e}")
            return {}

    def get_market_movers(self, index: str = "$SPX", direction: str = "up") -> list[dict]:
        """Top movers for index."""
        try:
            data = self._get(SCHWAB_MARKET_BASE, f"/movers/{index}",
                             {"sort": direction, "frequency": 0})
            return data.get("screeners", [])
        except Exception as e:
            print(f"[ATLAS] get_market_movers error: {e}")
            return []

    def snapshot(self) -> dict:
        """Full account snapshot — accounts + positions."""
        accounts = self.get_accounts()
        snap = {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "accounts": accounts,
        }
        return snap


if __name__ == "__main__":
    import sys
    agent = AtlasAgent()

    if len(sys.argv) > 1 and sys.argv[1] == "--auth":
        redirected_url = sys.argv[2]
        from schwab_client import _extract_auth_code_from_redirect
        code = _extract_auth_code_from_redirect(redirected_url)
        tok = agent.client.exchange_code_for_token(code)
        print("[ATLAS] Auth complete. Token saved. expires_at:", tok.get("expires_at"))
    else:
        snap = agent.snapshot()
        print(json.dumps(snap, indent=2, default=str))
