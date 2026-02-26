#!/usr/bin/env python3
"""
TRADING PREFLIGHT CHECK — Run before market open.
Exit 0 = all green. Exit 1 = fix required.

Usage:
    python3 trading/preflight.py          # full check
    python3 trading/preflight.py --fix    # auto-fix what's possible
"""

import sys
import os
import json
import time
import subprocess

# Ensure we load from the right directory
TRADING_DIR = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, TRADING_DIR)
os.chdir(TRADING_DIR)

ERRORS = []
WARNINGS = []
FIXES = []
AUTO_FIX = "--fix" in sys.argv


def ok(name, detail):
    print(f"  ✅ {name}: {detail}")

def fail(name, detail):
    ERRORS.append(f"{name}: {detail}")
    print(f"  ❌ {name}: {detail}")

def warn(name, detail):
    WARNINGS.append(f"{name}: {detail}")
    print(f"  ⚠️  {name}: {detail}")

def fixed(name, detail):
    FIXES.append(f"{name}: {detail}")
    print(f"  🔧 {name}: {detail}")


def check_config():
    print("\n[1/7] CONFIG & KEYS")
    try:
        from config import config
        config.validate()
        ok("Config", "validated")
    except Exception as e:
        fail("Config", str(e))
        return

    keys = {
        "ORATS": config.orats_api_key,
        "UnusualWhales": config.unusual_whales_api_key,
        "Massive": config.massive_api_key,
    }
    for name, key in keys.items():
        if key and len(key) > 10:
            ok(f"{name} key", f"{key[:8]}...")
        else:
            fail(f"{name} key", "MISSING or too short")


def check_env_files():
    print("\n[2/7] ENVIRONMENT FILES")
    required_keys = ["ORATS_API_KEY", "UNUSUAL_WHALES_API_KEY", "MASSIVE_API_KEY"]
    
    for d in [TRADING_DIR, TRADING_DIR.replace("/trading", "/trading-platform")]:
        env_path = os.path.join(d, ".env")
        if not os.path.exists(env_path):
            if AUTO_FIX:
                # Create .env from config
                from config import config
                with open(env_path, "w") as f:
                    f.write(f"ORATS_API_KEY={config.orats_api_key}\n")
                    f.write(f"UNUSUAL_WHALES_API_KEY={config.unusual_whales_api_key}\n")
                    f.write(f"MASSIVE_API_KEY={config.massive_api_key}\n")
                fixed(os.path.basename(d) + "/.env", "created from config")
            else:
                fail(os.path.basename(d) + "/.env", "missing")
            continue

        with open(env_path) as f:
            content = f.read()
        missing = [k for k in required_keys if k not in content]
        if missing:
            fail(os.path.basename(d) + "/.env", f"missing: {missing}")
        else:
            ok(os.path.basename(d) + "/.env", "all keys present")

    # Check Schwab creds specifically
    schwab_key = os.getenv("SCHWAB_API_KEY", "")
    schwab_secret = os.getenv("SCHWAB_APP_SECRET", "")
    env_path = os.path.join(TRADING_DIR, ".env")
    with open(env_path) as f:
        env_content = f.read()
    
    if "SCHWAB_API_KEY" not in env_content and not schwab_key:
        warn("Schwab creds", "SCHWAB_API_KEY not in .env or environment — token refresh will fail")
    elif schwab_key:
        ok("Schwab creds", "in environment")
    else:
        ok("Schwab creds", "in .env")


def check_unusual_whales():
    print("\n[3/7] UNUSUAL WHALES API")
    try:
        from unusual_whales import UnusualWhalesClient, _normalize_trades
        from config import config
        uw = UnusualWhalesClient(config.unusual_whales_api_key)
        
        flow = uw.get_options_flow("SPY", limit=3)
        ok("Flow", f"{len(flow)} records")
        
        # Type safety check
        for t in flow:
            for k in ["total_premium", "strike", "price", "bid", "ask"]:
                if k in t and not isinstance(t[k], (int, float, type(None))):
                    fail("Type safety", f"{k} is {type(t[k]).__name__}, expected numeric")
                    return
        ok("Type safety", "all numeric fields normalized")
        
        sent = uw.analyze_flow_sentiment("SPY")
        ok("Sentiment", f"SPY={sent['sentiment']}")
        
        score = uw.get_confirmation_score("SPY")
        ok("Confirmation", f"{score:.0f}/100")
        
    except Exception as e:
        fail("UnusualWhales", str(e))


def check_orats():
    print("\n[4/7] ORATS API")
    try:
        from orats_client import ORATSClient
        from config import config
        orats = ORATSClient(config.orats_api_key)
        
        ivr = orats.get_iv_rank("SPY")
        if ivr:
            ok("IV Rank", f"SPY IV={ivr.iv} Rank1Y={ivr.iv_rank_1y}")
        else:
            fail("IV Rank", "returned None")
            
        summary = orats.get_summary("SPY")
        if summary:
            ok("Summary", f"IV30d={summary.iv_30d}")
        else:
            fail("Summary", "returned None")
            
        core = orats.get_core("AAPL")
        if core:
            ok("Core", f"AAPL sector={core.sector_name}")
        else:
            fail("Core", "returned None")
            
    except Exception as e:
        fail("ORATS", str(e))


def check_massive():
    print("\n[5/7] MASSIVE API")
    try:
        import requests
        from config import config
        
        r = requests.get(
            f"https://api.massive.com/v3/reference/options/contracts?underlying_ticker=SPY&limit=1&apiKey={config.massive_api_key}",
            timeout=10,
        )
        if r.status_code == 200:
            ok("Contracts", "200 OK")
        else:
            warn("Contracts", f"status {r.status_code}")

        r2 = requests.get(
            f"https://api.massive.com/v2/aggs/ticker/SPY/prev?apiKey={config.massive_api_key}",
            timeout=10,
        )
        if r2.status_code == 200:
            ok("Prev day aggs", "200 OK")
        else:
            warn("Prev day aggs", f"status {r2.status_code}")
            
    except Exception as e:
        fail("Massive", str(e))


def check_schwab():
    print("\n[6/7] SCHWAB BROKER")
    try:
        from schwab_client import SchwabClient
        sc = SchwabClient()
        sc.load_token()
        
        if not sc.token:
            fail("Token", "no token file — need full OAuth flow")
            return
            
        if sc.token_is_expired():
            try:
                sc.refresh_access_token()
                ok("Token", f"refreshed, expires {sc.token.get('expires_at', '?')[:16]}")
            except Exception as e:
                fail("Token refresh", str(e))
                warn("Recovery", "Need SCHWAB_API_KEY + SCHWAB_APP_SECRET in .env")
                return
        else:
            ok("Token", f"valid, expires {sc.token.get('expires_at', '?')[:16]}")
        
        import requests
        headers = sc.access_header()
        r = requests.get(
            "https://api.schwabapi.com/trader/v1/accounts?fields=positions",
            headers=headers,
            timeout=10,
        )
        if r.status_code == 200:
            accts = r.json()
            ok("Accounts", f"{len(accts)} account(s)")
        else:
            fail("Accounts", f"status {r.status_code}")
            
    except Exception as e:
        fail("Schwab", str(e))


def check_file_sync():
    print("\n[7/7] FILE SYNC")
    src = os.path.join(TRADING_DIR, "unusual_whales.py")
    dst = src.replace("/trading/", "/trading-platform/")
    
    if os.path.exists(src) and os.path.exists(dst):
        with open(src) as f:
            src_content = f.read()
        with open(dst) as f:
            dst_content = f.read()
        
        if src_content == dst_content:
            ok("unusual_whales.py", "in sync")
        else:
            if AUTO_FIX:
                import shutil
                shutil.copy2(src, dst)
                fixed("unusual_whales.py", "synced trading → trading-platform")
            else:
                fail("unusual_whales.py", "OUT OF SYNC between trading/ and trading-platform/")
    
    # Clear __pycache__
    result = subprocess.run(
        ["find", TRADING_DIR, "-name", "__pycache__", "-type", "d"],
        capture_output=True, text=True, timeout=5,
    )
    if result.stdout.strip():
        if AUTO_FIX:
            os.system(f"find {TRADING_DIR} -name '__pycache__' -type d -exec rm -rf {{}} + 2>/dev/null")
            os.system(f"find {TRADING_DIR.replace('/trading', '/trading-platform')} -name '__pycache__' -type d -exec rm -rf {{}} + 2>/dev/null")
            fixed("__pycache__", "cleared")
        else:
            warn("__pycache__", "stale bytecode found — run with --fix")


def main():
    print("=" * 70)
    print("🔍 TRADING PREFLIGHT CHECK")
    print("=" * 70)
    
    check_config()
    check_env_files()
    check_unusual_whales()
    check_orats()
    check_massive()
    check_schwab()
    check_file_sync()
    
    print("\n" + "=" * 70)
    if FIXES:
        print(f"🔧 Auto-fixed {len(FIXES)} issues")
    if ERRORS:
        print(f"🔴 PREFLIGHT FAILED — {len(ERRORS)} error(s):")
        for e in ERRORS:
            print(f"   ❌ {e}")
        sys.exit(1)
    elif WARNINGS:
        print(f"🟡 PASSED with {len(WARNINGS)} warning(s)")
        for w in WARNINGS:
            print(f"   ⚠️  {w}")
    else:
        print("🟢 ALL SYSTEMS GREEN — READY TO TRADE")
    print("=" * 70)


if __name__ == "__main__":
    main()
