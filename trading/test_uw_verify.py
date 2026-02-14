from unusual_whales import UnusualWhalesClient
import os

api_key = os.getenv("UNUSUAL_WHALES_API_KEY", "86bbd090-a255-48dd-b70d-1dce74280e5a")
client = UnusualWhalesClient(api_key)

print(f"Testing COIN flow...")
try:
    result = client.analyze_flow_sentiment("COIN")
    print(f"COIN Sentiment: {result.get('sentiment')} (Confidence: {result.get('confidence'):.2f})")
    print(f"Net Premium: ${result.get('net_premium'):,.2f}")
    print(f"Trades: {result.get('total_trades')}")
except Exception as e:
    print(f"Error: {e}")
