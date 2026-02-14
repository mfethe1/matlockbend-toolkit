import os
import sys
# Add parent dir to path if needed, but we are in workspace root
sys.path.append(os.getcwd())

from trading.unusual_whales import UnusualWhalesClient
from trading.config import config

def check_strategy():
    try:
        uw_client = UnusualWhalesClient(api_key=config.unusual_whales_api_key)
        
        print("--- ELITE STRATEGY CHECK (UW) ---")
        
        # Check COIN (User focus: Short call on bounce)
        coin_sent = uw_client.analyze_flow_sentiment("COIN")
        print(f"COIN Sentiment: {coin_sent['sentiment']} ({coin_sent['confidence']:.2f})")
        print(f"  Bull Vol: {coin_sent['bullish_volume']:.0f}, Bear Vol: {coin_sent['bearish_volume']:.0f}")
        print(f"  Net Premium: ${coin_sent['net_premium']:,.0f}")
        
        # Check QQQ (User focus: Cleanup)
        qqq_sent = uw_client.analyze_flow_sentiment("QQQ")
        print(f"QQQ Sentiment: {qqq_sent['sentiment']} ({qqq_sent['confidence']:.2f})")
        print(f"  Bull Vol: {qqq_sent['bullish_volume']:.0f}, Bear Vol: {qqq_sent['bearish_volume']:.0f}")
        print(f"  Net Premium: ${qqq_sent['net_premium']:,.0f}")
        
    except Exception as e:
        print(f"Error checking strategy: {e}")

if __name__ == "__main__":
    check_strategy()
