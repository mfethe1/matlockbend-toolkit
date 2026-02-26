import sys
import os
import json
import datetime
import time

# Add parent directory to path to import sibling modules
# We are in trading/experiments/, so ".." is trading/
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from unusual_whales import UnusualWhalesClient
from massive_client import MassiveClient

# Config
UW_KEY = "86bbd090-a255-48dd-b70d-1dce74280e5a"
MASSIVE_KEY = "uOtZLv0MxT_iRLpgAfZznnGipU5zdinO"

def run_experiment():
    print("🚀 Starting UW -> Massive Bridge Test...")
    
    uw = UnusualWhalesClient(api_key=UW_KEY)
    massive = MassiveClient(api_key=MASSIVE_KEY)
    
    # 1. Get recent flow
    print("🔍 Fetching recent UW flow...")
    # Try getting whale trades to ensure we have data
    flow = uw.get_whale_trades(min_premium=10000)
    
    if not flow:
        print("❌ No flow data available at all.")
        return

    results = []
    
    print(f"✅ Got {len(flow)} trades. Analyzing top 3...")
    
    for trade in flow[:3]:
        # Updated field mapping based on API inspection
        ticker = trade.get('ticker') or trade.get('symbol')
        strike = float(trade.get('strike') or 0)
        exp = trade.get('expiry')
        opt_type = trade.get('type')
        premium = float(trade.get('total_premium') or 0)
        
        print(f"\nAnalyzing: {ticker} {exp} {strike} {opt_type} (Prem: ${premium:,.0f})")
        
        if not (ticker and strike and exp and opt_type):
            print(f"⚠️ Missing fields in: {json.dumps(trade, default=str)}")
            continue
            
        # Massive lookup
        # Massive expects YYYY-MM-DD
        # Check format of exp
        if '/' in str(exp):
             # Handle potentially different formats if needed, but UW usually sends YYYY-MM-DD
             pass

        snapshot = massive.get_options_snapshot(ticker, strike, exp, opt_type)
        
        if snapshot:
            greeks = snapshot.get('greeks', {}) or {}
            iv = snapshot.get('implied_volatility', 0)
            underlying = snapshot.get('underlying_asset', {})
            
            analysis = {
                "signal_ticker": ticker,
                "signal_strike": strike,
                "signal_exp": exp,
                "signal_type": opt_type,
                "uw_premium": premium,
                "massive_data": {
                    "found": True,
                    "delta": greeks.get('delta'),
                    "gamma": greeks.get('gamma'),
                    "iv": iv,
                    "underlying_price": underlying.get('price')
                },
                "tradeable": True if greeks.get('delta') is not None else False
            }
            results.append(analysis)
            print(f"✅ Massive Data: Delta={greeks.get('delta')}, IV={iv}, Stock=${underlying.get('price')}")
        else:
            print("❌ Massive lookup failed (contract not found or API error).")
            results.append({
                "signal_ticker": ticker,
                "signal_strike": strike,
                "signal_exp": exp,
                "signal_type": opt_type,
                "uw_premium": premium,
                "massive_data": {"found": False},
                "tradeable": False
            })

    # Output artifact
    # Use explicit path to avoid confusion
    timestamp = datetime.datetime.now().strftime("%Y-%m-%d")
    hour = datetime.datetime.now().strftime("%H00")
    
    # Define artifact path
    base_root = next(
        (p for p in ("/Volumes/EDrive-1/Projects", "/Volumes/EDrive/Projects", os.path.expanduser("~/EDrive-mount/Projects"))
        if os.path.isdir(p)),
        None,
    )
    if not base_root:
        base_root = "/Volumes/EDrive-1/Projects"
    base_dir = os.path.join(
        base_root,
        "agent-coordination",
        "toolstack-lab"
    )
    date_dir = os.path.join(base_dir, timestamp)
    os.makedirs(date_dir, exist_ok=True)
    
    filename = f"{hour}_uw_massive_bridge.json"
    outfile = os.path.join(date_dir, filename)
    
    with open(outfile, 'w') as f:
        json.dump(results, f, indent=2)
        
    print(f"\n✅ Artifact saved to {outfile}")
    
    # Create MD summary
    md_file = outfile.replace('.json', '.md')
    with open(md_file, 'w') as f:
        f.write(f"# UW -> Massive Bridge Test ({timestamp} {hour})\n\n")
        f.write(f"**Goal:** Validate bridging flow signals to execution data.\n\n")
        f.write(f"## Results\n\n")
        for res in results:
            found = res.get('massive_data', {}).get('found')
            ticker = res.get('signal_ticker')
            f.write(f"- **{ticker}**: {'✅ Match' if found else '❌ No Match'}\n")
            if found:
                data = res['massive_data']
                f.write(f"  - Delta: {data.get('delta')}\n")
                f.write(f"  - IV: {data.get('iv')}\n")
        
    print(f"✅ Summary saved to {md_file}")

if __name__ == "__main__":
    run_experiment()
