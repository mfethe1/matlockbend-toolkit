import sys
import os
import json
import datetime

# Setup paths
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))
from massive_client import MassiveClient

# Config
MASSIVE_KEY = "uOtZLv0MxT_iRLpgAfZznnGipU5zdinO"

def test_spxw_standardization():
    print("🚀 Testing SPXW Symbology Standardization...")
    massive = MassiveClient(api_key=MASSIVE_KEY)
    
    # Test internal ticker building
    # Before the fix, SPX would remain SPX. Now it should become SPXW.
    # We'll use a dummy strike and expiration to test the string construction
    ticker = "SPX"
    strike = 5000.0
    exp = "2026-03-20"
    opt_type = "call"
    
    occ = massive._build_option_ticker(ticker, strike, exp, opt_type)
    print(f"Input: {ticker} -> Output: {occ}")
    
    if "O:SPXW" in occ:
        print("✅ SUCCESS: SPX standardized to SPXW")
    else:
        print("❌ FAILURE: SPX not standardized")
        sys.exit(1)

    # Test actual lookup for a recent SPXW contract (using standard SPX ticker from flow)
    # Today is 2026-02-14. Let's look for a monthly or near-term.
    # Note: Massive might not have every weekly, but SPXW is the standard.
    print(f"\n🔍 Attempting Massive lookup for SPX (mapped to SPXW)...")
    snapshot = massive.get_options_snapshot("SPX", 5000, "2026-03-20", "call")
    
    if snapshot:
        print(f"✅ Received Data for standardized SPXW: Delta={snapshot.get('greeks', {}).get('delta')}")
    else:
        print("ℹ️ No data returned (expected if contract 5000C 2026-03-20 doesn't exist yet or market closed), but ticker mapping was verified.")

if __name__ == "__main__":
    test_spxw_standardization()
