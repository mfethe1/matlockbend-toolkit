"""
Shared config for all trading agents.
Loads from trading/.env and ~/.openclaw/trading.env automatically.
"""
from __future__ import annotations
import os
from pathlib import Path

_ENV_PATHS = [
    Path(__file__).parent.parent.parent / "trading" / ".env",
    Path.home() / ".openclaw" / "trading.env",
]

def load_env():
    for p in _ENV_PATHS:
        if p.exists():
            with open(p) as f:
                for line in f:
                    line = line.strip()
                    if line and "=" in line and not line.startswith("#"):
                        k, v = line.split("=", 1)
                        k = k.strip(); v = v.strip().strip('"').strip("'")
                        if k and k not in os.environ:
                            os.environ[k] = v

load_env()

# ── API credentials ──────────────────────────────────────────────
SCHWAB_API_KEY    = os.getenv("SCHWAB_API_KEY", "")
SCHWAB_APP_SECRET = os.getenv("SCHWAB_APP_SECRET", "")
SCHWAB_REDIRECT   = os.getenv("SCHWAB_REDIRECT_URI", "https://127.0.0.1")
SCHWAB_TOKEN_PATH = str(Path(__file__).parent.parent.parent / "trading" / "schwab_token.json")

UW_API_KEY        = os.getenv("UNUSUAL_WHALES_API_KEY", "")
ORATS_API_KEY     = os.getenv("ORATS_API_KEY", "")
MASSIVE_API_KEY   = os.getenv("MASSIVE_API_KEY", "")

# ── Paper trading mode (ALWAYS True until explicitly overridden) ──
PAPER_TRADING: bool = os.getenv("PAPER_TRADING", "true").lower() == "true"

# ── Risk limits ──────────────────────────────────────────────────
MAX_POSITION_SIZE_USD  = float(os.getenv("MAX_POSITION_USD",  "500"))
MAX_DAILY_LOSS_USD     = float(os.getenv("MAX_DAILY_LOSS_USD", "200"))
MAX_OPEN_POSITIONS     = int(os.getenv("MAX_OPEN_POSITIONS",   "5"))
MIN_CONVICTION_SCORE   = float(os.getenv("MIN_CONVICTION",     "0.45"))  # paper mode: lower threshold

# ── Paths ─────────────────────────────────────────────────────────
AGENTS_ROOT  = Path(__file__).parent.parent
PAPER_LOG    = AGENTS_ROOT / "paper_trading" / "paper_trades.jsonl"
SIGNAL_LOG   = AGENTS_ROOT / "paper_trading" / "signals.jsonl"
SENTINEL_LOG = AGENTS_ROOT / "paper_trading" / "sentinel_reviews.jsonl"

# Ensure all log files exist so read-tool and jsonl appenders never get ENOENT
for _log in (PAPER_LOG, SIGNAL_LOG, SENTINEL_LOG):
    _log.parent.mkdir(parents=True, exist_ok=True)
    _log.touch(exist_ok=True)
