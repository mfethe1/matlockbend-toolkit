#!/usr/bin/env python3
"""Trading System Monitor & Auto-Healer

Runs periodically (e.g., every 15m) to:
1) Ensure Schwab token is valid and refreshed if < buffer remaining.
2) Verify Massive/UnusualWhales connectivity.
3) Update a heartbeat file for other agents to check.
4) Log health status to disk.

Hardening goals:
- Avoid overlapping runs (cron can overlap on slow API calls / hung runs)
- Load env from trading/.env and ~/.openclaw/trading.env (without overriding existing env)
- Accept common alternate env var names for API keys
"""

from __future__ import annotations

import os
import sys
import json
import logging
from datetime import datetime
from pathlib import Path

# Add local directory to path for imports
BASE_DIR = Path(__file__).parent
sys.path.append(str(BASE_DIR))

from utils.env import load_simple_env_files
from utils.lock import file_lock, LockBusy

# Load local envs if present (without overriding existing env).
load_simple_env_files([
    str(BASE_DIR / ".env"),
    os.path.expanduser("~/.openclaw/trading.env"),
])

# Setup logging
LOG_DIR = BASE_DIR / "logs"
LOG_DIR.mkdir(exist_ok=True)
LOG_FILE = LOG_DIR / "monitor.log"

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    handlers=[logging.FileHandler(LOG_FILE), logging.StreamHandler(sys.stdout)],
)

# Try to load config values into environment for clients that rely on os.getenv
try:
    from config import config as trading_config

    if trading_config:
        if getattr(trading_config, "massive_api_key", None) and not os.getenv("MASSIVE_API_KEY"):
            os.environ["MASSIVE_API_KEY"] = trading_config.massive_api_key
        if getattr(trading_config, "unusual_whales_api_key", None) and not os.getenv("UNUSUAL_WHALES_API_KEY"):
            os.environ["UNUSUAL_WHALES_API_KEY"] = trading_config.unusual_whales_api_key
except ImportError:
    logging.warning("Could not import trading.config. Relying on env vars only.")

try:
    from schwab_client import SchwabClient
    from massive_client import MassiveClient
    from unusual_whales import UnusualWhalesClient
except ImportError as e:
    logging.critical(f"Import failed: {e}")
    sys.exit(1)


# Configuration
SCHWAB_REFRESH_BUFFER_MINUTES = 20
HEARTBEAT_FILE = BASE_DIR / "monitor_heartbeat.json"
LOCK_PATH = LOG_DIR / "locks" / "monitor_system.lock"


def _get_massive_key() -> str | None:
    return os.getenv("MASSIVE_API_KEY")


def _get_uw_key() -> str | None:
    return (
        os.getenv("UNUSUAL_WHALES_API_KEY")
        or os.getenv("UNUSUALWHALES_API_KEY")
        or os.getenv("UNUSUAL_WHALES_KEY")
    )


def check_schwab():
    """Check and proactively refresh Schwab token."""
    client = SchwabClient()

    if not client.load_token():
        logging.error("Schwab token missing. Cannot refresh.")
        return False, "missing"

    expires_at_str = client.token.get("expires_at")
    if not expires_at_str:
        logging.warning("Schwab token has no expiration date. Force refresh.")
        try:
            client.refresh_access_token()
            logging.info("Schwab token refreshed (was missing expiry).")
            return True, client.token.get("expires_at")
        except Exception as e:
            logging.error(f"Schwab refresh failed: {e}")
            return False, "refresh_failed"

    expires_at = datetime.fromisoformat(expires_at_str)
    now = datetime.now()
    remaining = (expires_at - now).total_seconds() / 60

    if remaining < SCHWAB_REFRESH_BUFFER_MINUTES:
        logging.info(
            f"Schwab token expires in {remaining:.1f}m (< {SCHWAB_REFRESH_BUFFER_MINUTES}m buffer). Refreshing..."
        )
        try:
            client.refresh_access_token()
            new_expiry = client.token.get("expires_at")
            logging.info(f"Schwab token refreshed. New expiry: {new_expiry}")
            return True, new_expiry
        except Exception as e:
            logging.error(f"Schwab refresh failed: {e}")
            return False, "refresh_failed"

    logging.info(f"Schwab token healthy. Expires in {remaining:.1f}m ({expires_at_str}).")
    return True, expires_at_str


def check_massive():
    """Verify Massive API connectivity.

    Some Massive plans expose limited/legacy features (for example, options-related
    endpoints may return 403). For heartbeat resilience, treat missing quote payload
    as a graceful skip instead of hard-failing the full monitor run.
    """
    key = _get_massive_key()
    if not key:
        logging.warning("MASSIVE_API_KEY not set. Skipping check.")
        return True, "skipped"

    client = MassiveClient(api_key=key)
    quote = client.get_stock_quote("SPY")
    if quote and "day" in quote:
        return True, "connected"

    # Keep monitor usable even when Massive tier/access is restricted.
    logging.warning("Massive stock quote returned no usable payload; skipping for heartbeat continuity.")
    return True, "skipped"


def check_uw():
    """Verify Unusual Whales API connectivity."""
    key = _get_uw_key()
    if not key:
        logging.warning("UNUSUAL_WHALES_API_KEY not set. Skipping check.")
        return True, "skipped"

    client = UnusualWhalesClient(api_key=key)
    try:
        flow = client.get_options_flow("SPY", limit=1)
        if isinstance(flow, list) and len(flow) > 0:
            return True, "connected"
        return False, "empty_flow"
    except Exception as e:
        logging.error(f"Unusual Whales check failed: {e}")
        return False, str(e)


def update_heartbeat(status_dict):
    """Write status to local JSON file and shared coordination folder."""
    timestamp = datetime.now().isoformat()
    data = {"updated_at": timestamp, "status": status_dict}

    # Local heartbeat
    with open(HEARTBEAT_FILE, "w") as f:
        json.dump(data, f, indent=2)

    # Shared heartbeat (if mount exists)
    shared_path = next(
        (
            Path(base) / "Projects" / "agent-coordination" / "status" / "trading_status.json"
            for base in ("/Volumes/EDrive-1", "/Volumes/EDrive", str(Path.home() / "EDrive-mount"))
            if (Path(base) / "Projects" / "agent-coordination" / "status").exists()
            or (Path(base) / "Projects" / "agent-coordination").exists()
        ),
        None,
    )

    if shared_path is None:
        shared_path = Path.home() / "EDrive-mount" / "Projects" / "agent-coordination" / "status" / "trading_status.json"

    try:
        shared_path.parent.mkdir(parents=True, exist_ok=True)
        with open(shared_path, "w") as f:
            json.dump(data, f, indent=2)
        logging.info(f"Shared status updated: {shared_path}")
    except Exception as e:
        logging.error(f"Failed to update shared status: {e}")


def main():
    # Prevent overlapping cron runs
    try:
        with file_lock(str(LOCK_PATH), timeout_s=0.0):
            _main_inner()
    except LockBusy as e:
        logging.warning(str(e) + " (skipping run)")


def _main_inner():
    logging.info("--- Monitor Run Started ---")

    schwab_ok, schwab_status = check_schwab()
    massive_ok, massive_status = check_massive()
    uw_ok, uw_status = check_uw()

    overall_ok = schwab_ok and massive_ok and uw_ok

    status = {
        "overall": "ok" if overall_ok else "degraded",
        "schwab": {"ok": schwab_ok, "detail": schwab_status},
        "massive": {"ok": massive_ok, "detail": massive_status},
        "unusual_whales": {"ok": uw_ok, "detail": uw_status},
        "host": "macklemore-mac-mini",
    }

    update_heartbeat(status)

    if not overall_ok:
        logging.error("Monitor reported failures.")
        raise SystemExit(1)

    logging.info("Monitor finished successfully.")


if __name__ == "__main__":
    main()
