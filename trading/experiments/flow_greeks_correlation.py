"""
Experiment: Flow-Greeks Correlation Scanner
Goal: Correlate large UnusualWhales flow with Massive.com Greeks to identify high-conviction directional trades.
"""

import sys
import os
from datetime import datetime
import json
import time

# Add parent directory to path to import modules
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from config import config
from unusual_whales import UnusualWhalesClient
from massive_client import MassiveClient

def analyze_trade_intent(trade: dict, greeks: dict) -> str:
    """
    Determine the likely intent of a trade based on Greeks.
    """
    delta = abs(greeks.get('delta', 0.0))
    option_type = str(trade.get('option_type', '')).upper()
    
    if delta > 0.7:
        return "DEEP_ITM_DIRECTIONAL (Stock Replacement?)"
    elif delta > 0.4:
        return "ATM_DIRECTIONAL (Aggressive)"
    elif delta < 0.2:
        return "OTM_LOTTO_OR_HEDGE"
    else:
        return "NEUTRAL_OR_SWING"

def main():
    print(f"🚀 Starting Flow-Greeks Correlation Experiment at {datetime.now()}")
    
    # Initialize Clients
    uw_client = UnusualWhalesClient(api_key=config.unusual_whales_api_key)
    massive_client = MassiveClient(api_key=config.massive_api_key)
    
    # 1. Fetch Whale Trades
    print("\n🔍 Fetching Whale Trades from UnusualWhales (min_premium=$50k)...")
    whale_trades = uw_client.get_whale_trades(min_premium=50000)
    
    if not whale_trades:
        print("❌ No whale trades found.")
        return

    print(f"✅ Found {len(whale_trades)} trades. analyzing top 10...")
    
    results = []
    
    # Analyze top 10 trades to avoid rate limits during test
    for i, trade in enumerate(whale_trades[:10]):
        try:
            # Map keys based on actual API response (v3/v2 mixed)
            ticker = trade.get('ticker_symbol') or trade.get('ticker')
            
            raw_strike = trade.get('strike_price') or trade.get('strike')
            strike = float(raw_strike) if raw_strike else 0.0
            
            expiry = trade.get('expiration_date') or trade.get('expiry')
            
            op_type = trade.get('option_type') or trade.get('type')
            
            raw_premium = trade.get('premium') or trade.get('total_premium')
            premium = float(raw_premium) if raw_premium else 0.0
            
            if not all([ticker, strike, expiry, op_type]):
                print(f"⚠️ Skipping incomplete trade data: {trade}")
                continue
                
            print(f"\n[{i+1}/10] Analyzing {ticker} {expiry} {strike} {op_type} (${premium:,.0f})...")
            
            # 2. Fetch Greeks from Massive
            # Massive expects 'call' or 'put'
            normalized_type = 'call' if str(op_type).upper() == 'CALL' else 'put'
            
            # Add delay to respect rate limits
            time.sleep(0.2)
            
            snapshot = massive_client.get_options_snapshot(
                ticker=ticker,
                strike=strike,
                expiration=expiry,
                option_type=normalized_type
            )
            
            if not snapshot:
                print(f"   ❌ Greek fetch failed for {ticker}")
                continue
                
            greeks = snapshot.get('greeks', {})
            iv = snapshot.get('implied_volatility', 0)
            underlying_price = snapshot.get('underlying_asset', {}).get('price', 0)
            
            # 3. Analyze Intent
            intent = analyze_trade_intent(trade, greeks)
            
            trade_data = {
                'ticker': ticker,
                'expiry': expiry,
                'strike': strike,
                'type': op_type,
                'premium': premium,
                'underlying_price': underlying_price,
                'greeks': greeks,
                'iv': iv,
                'intent': intent
            }
            results.append(trade_data)
            
            # Print Correlation
            delta = greeks.get('delta', 'N/A')
            print(f"   👉 Underlying: ${underlying_price}")
            print(f"   👉 Greeks: Delta={delta}, IV={iv:.2f}")
            print(f"   👉 Intent: {intent}")
            
        except Exception as e:
            print(f"   ❌ Error analyzing trade: {e}")
            continue

    # 4. Save Artifacts
    base_root = next(
        (p for p in ("/Volumes/EDrive-1/Projects", "/Volumes/EDrive/Projects", os.path.expanduser("~/EDrive-mount/Projects"))
        if os.path.isdir(p)),
        None,
    )
    if not base_root:
        base_root = "/Volumes/EDrive-1/Projects"
    output_dir = os.path.join(base_root, "agent-coordination", "toolstack-lab", "2026-02-14")
    os.makedirs(output_dir, exist_ok=True)
    
    filename = f"flow_greeks_correlation_{datetime.now().strftime('%H%M')}.json"
    filepath = os.path.join(output_dir, filename)
    
    with open(filepath, 'w') as f:
        json.dump(results, f, indent=2)
        
    print(f"\n✅ Analysis complete. Saved {len(results)} records to {filepath}")

if __name__ == "__main__":
    main()
