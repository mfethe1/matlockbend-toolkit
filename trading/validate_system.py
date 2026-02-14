#!/usr/bin/env python3
"""
Trading System Validation Checklist
Run this before market open to verify all systems are go.
"""

import os
import sys
import json
import subprocess
from datetime import datetime
import time
from pathlib import Path

# Add current directory to path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

try:
    from schwab_client import SchwabClient
    from massive_client import MassiveClient
    from unusual_whales import UnusualWhalesClient
except ImportError as e:
    print(f"❌ ImportError: {e}")
    sys.exit(1)

# API Keys
# Prefer env vars; fall back to trading.config defaults (single source of truth).
try:
    from config import config as trading_config
except Exception:
    trading_config = None

MASSIVE_KEY = os.getenv("MASSIVE_API_KEY") or (getattr(trading_config, "massive_api_key", None) if trading_config else None)
UW_KEY = os.getenv("UNUSUAL_WHALES_API_KEY") or (getattr(trading_config, "unusual_whales_api_key", None) if trading_config else None)

def check_schwab():
    print("\n🔹 Checking Schwab Connectivity...")

    # Ensure token path is stable regardless of current working directory.
    # Priority: explicit override -> script-relative default.
    token_override = os.getenv("SCHWAB_TOKEN_PATH")
    token_default = str(Path(__file__).resolve().parent / "schwab_token.json")

    client = SchwabClient(token_path=token_override or token_default)
    
    if not os.path.exists(client.token_path):
        print(f"❌ Token file missing: {client.token_path}")
        print("   -> Run 'python3 schwab_client.py --init' to authenticate.")
        return False
    
    if client.token_is_expired():
        print("⚠️ Token is expired or expiring soon.")
        try:
            print("   Attempting refresh...")
            client.refresh_access_token()
            print("✅ Refresh successful.")
            return True
        except Exception as e:
            print(f"❌ Refresh failed: {e}")
            return False
    
    # Try to load token
    if client.load_token():
        expires_at = client.token.get("expires_at", "Unknown")
        print(f"✅ Token valid. Expires: {expires_at}")
        
        # Check file age for refresh token health (Schwab refresh tokens last 7 days)
        file_age_days = (time.time() - os.path.getmtime(client.token_path)) / 86400
        if file_age_days > 6:
            print(f"⚠️ WARNING: Token file is {file_age_days:.1f} days old. Refresh token may expire soon (7-day limit).")
            print("   Consider running 'python3 schwab_client.py --init' to re-authenticate manually.")
            
        return True
    else:
        print("❌ Failed to load token.")
        return False

def check_massive():
    print("\n🔹 Checking Massive (Polygon) API...")
    if not MASSIVE_KEY:
        print("❌ MASSIVE_API_KEY not set (and no fallback found in trading.config).")
        return False

    client = MassiveClient(api_key=MASSIVE_KEY)
    
    try:
        # Simple quote check
        quote = client.get_stock_quote("SPY")
        if quote and 'day' in quote:
            price = quote['day'].get('c')
            print(f"✅ Connection successful. SPY Price: ${price}")
            return True
        else:
            print("⚠️ Connection returned no data for SPY.")
            return False
    except Exception as e:
        print(f"❌ Massive API check failed: {e}")
        return False

def check_uw():
    print("\n🔹 Checking Unusual Whales API...")
    if not UW_KEY:
        print("❌ UNUSUAL_WHALES_API_KEY not set (and no fallback found in trading.config).")
        return False

    client = UnusualWhalesClient(api_key=UW_KEY)
    
    try:
        # Simple flow check
        flow = client.get_options_flow("SPY", limit=1)
        if isinstance(flow, list):
            if len(flow) > 0:
                print(f"✅ Connection successful. Retrieved {len(flow)} flow items.")
                return True
            else:
                print("⚠️ Connection returned empty list for SPY (Unexpected).")
                return False
        else:
            print("⚠️ Connection returned unexpected format.")
            return False
    except Exception as e:
        print(f"❌ UW API check failed: {e}")
        return False

def check_cron_health():
    print("\n🔹 Checking Cron Job Health...")
    try:
        # Run openclaw cron list via subprocess
        try:
            result = subprocess.run(["openclaw", "cron", "list"], capture_output=True, text=True, check=False)
        except FileNotFoundError:
            print("⚠️ 'openclaw' command not found in PATH. Skipping cron check.")
            return True

        if result.returncode != 0:
            print(f"⚠️ Could not query cron list: {result.stderr}")
            return True 
        
        output = result.stdout
        lines = output.splitlines()
        
        error_jobs = []
        for line in lines:
            if " error " in line.lower() or line.strip().endswith("error"):
                clean_line = " ".join(line.split())
                error_jobs.append(clean_line)
        
        if error_jobs:
            print(f"❌ Found {len(error_jobs)} failed cron jobs:")
            for job in error_jobs:
                print(f"   -> {job}")
            return False
            
        print("✅ No cron jobs in 'error' state.")
        return True
        
    except Exception as e:
        print(f"⚠️ Cron check failed: {e}")
        return False

def main():
    print(f"🚀 Trading System Validation - {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print("=" * 60)
    
    results = {
        "Cron Health": check_cron_health(),
        "Schwab": check_schwab(),
        "Massive": check_massive(),
        "UnusualWhales": check_uw()
    }
    
    print("\n" + "=" * 60)
    print("📊 VALIDATION SUMMARY")
    print("-" * 60)
    
    all_pass = True
    for system, status in results.items():
        icon = "✅" if status else "❌"
        print(f"{icon} {system:<15} : {'READY' if status else 'FAIL'}")
        if not status:
            all_pass = False
            
    print("-" * 60)
    if all_pass:
        print("🟢 ALL SYSTEMS GO. Ready for trading.")
        sys.exit(0)
    else:
        print("🔴 SYSTEM FAILURE. Do not trade until resolved.")
        sys.exit(1)

if __name__ == "__main__":
    main()
