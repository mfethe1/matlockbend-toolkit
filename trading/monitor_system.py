#!/usr/bin/env python3
"""
Trading System Monitor & Auto-Healer
Runs periodically (e.g., every 15m) to:
1. Ensure Schwab token is valid and refreshed if < 20m remaining.
2. Verify Massive/UnusualWhales connectivity.
3. Update a heartbeat file for other agents to check.
4. Log health status to disk.
"""

import os
import sys
import json
import time
import logging
from datetime import datetime, timedelta
from pathlib import Path

# Setup logging
LOG_DIR = Path(__file__).parent / "logs"
LOG_DIR.mkdir(exist_ok=True)
LOG_FILE = LOG_DIR / "monitor.log"

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    handlers=[
        logging.FileHandler(LOG_FILE),
        logging.StreamHandler(sys.stdout)
    ]
)

# Add local directory to path for imports
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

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
HEARTBEAT_FILE = Path(__file__).parent / "monitor_heartbeat.json"

def check_schwab():
    """Check and proactively refresh Schwab token."""
    client = SchwabClient()
    
    if not client.load_token():
        logging.error("Schwab token missing. Cannot refresh.")
        return False, "missing"

    # Check expiry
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
        logging.info(f"Schwab token expires in {remaining:.1f}m (< {SCHWAB_REFRESH_BUFFER_MINUTES}m buffer). Refreshing...")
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
    """Verify Massive API connectivity."""
    key = os.getenv("MASSIVE_API_KEY")
    if not key:
        logging.warning("MASSIVE_API_KEY not set. Skipping check.")
        return True, "skipped"

    client = MassiveClient(api_key=key)
    try:
        quote = client.get_stock_quote("SPY")
        if quote and 'day' in quote:
            return True, "connected"
        return False, "no_data"
    except Exception as e:
        logging.error(f"Massive check failed: {e}")
        return False, str(e)

def check_uw():
    """Verify Unusual Whales API connectivity."""
    key = os.getenv("UNUSUAL_WHALES_API_KEY")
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
    data = {
        "updated_at": timestamp,
        "status": status_dict
    }
    
    # Local heartbeat
    with open(HEARTBEAT_FILE, "w") as f:
        json.dump(data, f, indent=2)
        
    # Shared heartbeat (if mount exists)
    shared_path = Path(os.path.expanduser("~/EDrive-mount/Projects/agent-coordination/status/trading_status.json"))
    if shared_path.parent.exists():
        try:
            with open(shared_path, "w") as f:
                json.dump(data, f, indent=2)
            logging.info(f"Shared status updated: {shared_path}")
        except Exception as e:
            logging.error(f"Failed to update shared status: {e}")
    else:
        logging.warning(f"Shared status path not found: {shared_path.parent}")

def main():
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
        "host": "macklemore-mac-mini"
    }
    
    update_heartbeat(status)
    
    if not overall_ok:
        logging.error("Monitor reported failures.")
        sys.exit(1)
        
    logging.info("Monitor finished successfully.")

if __name__ == "__main__":
    main()
