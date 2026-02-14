import sys
import os
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from unusual_whales import UnusualWhalesClient
from config import config
import json

try:
    print(f"Connecting to UnusualWhales with key: {config.unusual_whales_api_key[:5]}...")
    client = UnusualWhalesClient(config.unusual_whales_api_key)
    # Test flow scan
    print("Testing flow scan for SPY...")
    flow = client.get_options_flow("SPY", limit=5)
    print(f"Flow count: {len(flow)}")
    if flow:
        print(f"Sample trade: {json.dumps(flow[0], default=str)}")
    
    # Test sentiment
    print("Testing sentiment for SPY...")
    sentiment = client.analyze_flow_sentiment("SPY")
    print(f"Sentiment: {json.dumps(sentiment, indent=2)}")

except Exception as e:
    print(f"Error: {e}")
