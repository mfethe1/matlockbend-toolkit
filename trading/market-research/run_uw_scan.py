import os
import json
from trading.unusual_whales import UnusualWhalesClient

def get_config():
    # Read TOOLS.md to find the UnusualWhales API Key
    # Or just hardcode since I know it from context
    api_key = "86bbd090-a255-48dd-b70d-1dce74280e5a"
    return api_key

def main():
    api_key = get_config()
    client = UnusualWhalesClient(api_key=api_key)
    
    tickers = ["SPY", "QQQ", "RSP", "XLE", "XLK", "ORCL", "XLI", "XOM"]
    results = {}
    
    print(f"Scanning {len(tickers)} tickers for Unusual Whales flow...")
    for ticker in tickers:
        sentiment = client.analyze_flow_sentiment(ticker)
        results[ticker] = sentiment
        print(f"[{ticker}] Sentiment: {sentiment['sentiment']} | Confidence: {sentiment['confidence']:.2f}")
    
    # Also check general Whale trades
    whales = client.get_whale_trades(min_premium=250000)
    print(f"\nFetched {len(whales)} massive whale trades (> $250k premium)")
    
    output = {
        "ticker_sentiment": results,
        "massive_whales": whales[:10]  # Keep it small
    }
    
    with open("trading/market-research/uw_scan_latest.json", "w") as f:
        json.dump(output, f, indent=2)
    print("\nSaved scan results to trading/market-research/uw_scan_latest.json")

if __name__ == "__main__":
    main()
