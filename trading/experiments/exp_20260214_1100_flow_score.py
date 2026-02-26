import os
import json
import sys
from datetime import datetime
from typing import List, Dict

# Ensure we can import from the trading directory
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '../..')))

from unusual_whales import UnusualWhalesClient
from massive_client import MassiveClient
from config import config

def run_experiment():
    print("Starting Toolstack Pressure-Test Experiment: UW Flow -> Massive Scoring")
    
    uw = UnusualWhalesClient(api_key=config.unusual_whales_api_key)
    massive = MassiveClient(api_key=config.massive_api_key)
    
    # 1. Pick a few active tickers from local research or recent flow
    # (In a real run, this might come from a fresh scan)
    tickers = ["AAPL", "TSLA", "NVDA", "SPY"]
    results = []

    for ticker in tickers:
        print(f"Analyzing {ticker}...")
        try:
            # Get flow sentiment from UnusualWhales
            sentiment = uw.analyze_flow_sentiment(ticker)
            
            # Get current stock price and IV from Massive
            quote = massive.get_stock_quote(ticker)
            
            # Synthesize a "Candidate Score"
            # Logic: (Bullishness - Bearishness) weighted by volume and current price distance
            score = 0
            if sentiment:
                bullish = sentiment.get('bullish_volume', 0)
                bearish = sentiment.get('bearish_volume', 0)
                net_premium = sentiment.get('net_premium', 0.0)
                
                # Simple Score: Net Volume / 100 + Net Premium / 100,000
                score = ((bullish - bearish) / 100) + (net_premium / 100000)
            
            candidate = {
                "ticker": ticker,
                "timestamp": datetime.now().isoformat(),
                "uw_sentiment": sentiment,
                "massive_quote": quote,
                "synthesized_score": round(score, 2)
            }
            results.append(candidate)
            print(f"  Score: {candidate['synthesized_score']}")
            
        except Exception as e:
            print(f"  Error analyzing {ticker}: {str(e)}")

    # 2. Output Artifacts
    projects_root = next(
        (p for p in ("/Volumes/EDrive-1/Projects", "/Volumes/EDrive/Projects", os.path.expanduser("~/EDrive-mount/Projects"))
        if os.path.isdir(p)),
        None,
    )
    if not projects_root:
        projects_root = "/Volumes/EDrive-1/Projects"
    output_dir = os.path.join(
        projects_root,
        "agent-coordination",
        "toolstack-lab",
        "2026-02-14/"
    )
    output_file = os.path.join(output_dir, "1100_flow_to_score.json")
    
    with open(output_file, 'w') as f:
        json.dump(results, f, indent=2)
    
    print(f"Results saved to {output_file}")

if __name__ == "__main__":
    run_experiment()
