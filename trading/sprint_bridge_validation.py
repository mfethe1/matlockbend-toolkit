import sys
import os
import json
import datetime
from pathlib import Path
from typing import List, Dict

# Workspace paths
WORKSPACE = "/Users/mfethe/openclaw-shared/workspace"
sys.path.append(WORKSPACE)
sys.path.append(os.path.join(WORKSPACE, "trading"))

from trading.unusual_whales import UnusualWhalesClient
from trading.massive_client import MassiveClient

# Config (Macklemore's keys)
UW_KEY = "86bbd090-a255-48dd-b70d-1dce74280e5a"
MASSIVE_KEY = "uOtZLv0MxT_iRLpgAfZznnGipU5zdinO"

def run_sprint():
    print("🎤 Macklemore's Trading Intelligence Sprint: UW -> Massive Bridge Validation")
    
    uw = UnusualWhalesClient(api_key=UW_KEY)
    massive = MassiveClient(api_key=MASSIVE_KEY)
    
    # 1. Fetch current whale flow (min $25k premium for high signal)
    print("🔍 Fetching high-premium whale trades (min $25k)...")
    flow = uw.get_whale_trades(min_premium=25000)
    
    if not flow:
        print("❌ No high-premium flow data available.")
        return

    results = []
    print(f"✅ Got {len(flow)} trades. Analyzing top 5 valid signals...")
    
    count = 0
    for trade in flow:
        if count >= 5: break
        
        ticker = trade.get('ticker') or trade.get('symbol')
        strike = float(trade.get('strike') or 0)
        exp = trade.get('expiry') or trade.get('expiration')
        opt_type = trade.get('type') or trade.get('option_type')
        premium = float(trade.get('total_premium') or trade.get('premium') or 0)
        
        if not (ticker and strike and exp and opt_type):
            continue
            
        print(f"[{count+1}] Analyzing {ticker} {exp} {strike}{opt_type[0].upper()} (${premium:,.0f} prem)")
        
        # Massive Snapshot (includes Greeks and IV)
        snapshot = massive.get_options_snapshot(ticker, strike, exp, opt_type)
        
        analysis = {
            "timestamp": datetime.datetime.now().isoformat(),
            "ticker": ticker,
            "strike": strike,
            "expiry": exp,
            "type": opt_type,
            "premium": premium,
            "massive": {
                "found": False,
                "delta": None,
                "gamma": None,
                "iv": None,
                "stock_price": None
            }
        }
        
        if snapshot:
            greeks = snapshot.get('greeks', {}) or {}
            underlying = snapshot.get('underlying_asset', {})
            analysis["massive"].update({
                "found": True,
                "delta": greeks.get('delta'),
                "gamma": greeks.get('gamma'),
                "iv": snapshot.get('implied_volatility'),
                "stock_price": underlying.get('price')
            })
            print(f"   ✅ Bridge Match: Delta={analysis['massive']['delta']}, IV={analysis['massive']['iv']}")
        else:
            # Check if it's SPXW (known lookup issue)
            if ticker == 'SPXW':
                print("   ⚠️ SPXW identified. Massive often requires 'SPX' for snapshots.")
                # Attempt SPX fallback
                alt_snapshot = massive.get_options_snapshot('SPX', strike, exp, opt_type)
                if alt_snapshot:
                     greeks = alt_snapshot.get('greeks', {}) or {}
                     underlying = alt_snapshot.get('underlying_asset', {})
                     analysis["massive"].update({
                        "found": True,
                        "ticker_used": "SPX",
                        "delta": greeks.get('delta'),
                        "iv": alt_snapshot.get('implied_volatility'),
                        "stock_price": underlying.get('price')
                     })
                     print(f"   ✅ SPX Fallback Match: Delta={analysis['massive']['delta']}")
                else:
                    print("   ❌ Match Failed (even with SPX fallback).")
            else:
                print("   ❌ Match Failed.")

        results.append(analysis)
        count += 1

    # Save to EDrive Progress
    timestamp = datetime.datetime.now().strftime("%Y-%m-%d-%H%M")
    base_root = next(
        (p for p in ("/Volumes/EDrive-1/Projects", "/Volumes/EDrive/Projects", str(Path.home() / "EDrive-mount/Projects"))
        if Path(p).exists())
    , None)
    if not base_root:
        base_root = "/Volumes/EDrive-1/Projects"
    base_path = f"{base_root}/agent-coordination/progress"
    filename = f"{timestamp}-optionsflow-sprint.json"
    full_path = os.path.join(base_path, filename)
    
    with open(full_path, 'w') as f:
        json.dump(results, f, indent=2)
    
    print(f"\n✅ Sprint Complete. Artifact: {full_path}")
    
    # Check for actionable signals (High Delta + High Premium)
    for res in results:
        if res['massive']['found'] and res['massive']['delta']:
            delta = abs(res['massive']['delta'])
            if delta > 0.4 and res['premium'] > 50000:
                 print(f"🔥 ALERT: High Conviction Signal in {res['ticker']} (Delta {delta:.2f}, ${res['premium']:,.0f} Prem)")

if __name__ == "__main__":
    run_sprint()
