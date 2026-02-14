
import sys
import os
sys.path.append(os.getcwd())
from trading.unusual_whales import UnusualWhalesClient

# Use the key from VALIDATE_SYSTEM if not in env
api_key = os.getenv("UNUSUAL_WHALES_API_KEY", "86bbd090-a255-48dd-b70d-1dce74280e5a")
client = UnusualWhalesClient(api_key=api_key)

print("Testing get_options_flow for COIN...")
try:
    flow = client.get_options_flow("COIN", limit=5)
    print(f"Retrieved {len(flow)} flow items for COIN")
    if len(flow) > 0:
        print("Sample item keys:", flow[0].keys())
        # Check if sentiment logic runs without crashing
        sentiment = client.analyze_flow_sentiment("COIN")
        print("Sentiment analysis result:", sentiment)
except Exception as e:
    print(f"Error: {e}")
