"""
UW Massive Integration Test
Fetches top active tickers from UW and cross-references with Massive Greeks.
Output: Markdown report of high-conviction candidates.
"""

import sys
import os
import json
from datetime import datetime, timedelta

# Add workspace root to sys.path
sys.path.append(os.getcwd())

from trading.config import config
from trading.unusual_whales import UnusualWhalesClient
from trading.massive_client import MassiveClient

def run_integration_test():
    print("🚀 Starting UW + Massive Integration Test...")
    
    # Initialize clients
    uw_client = UnusualWhalesClient(config.unusual_whales_api_key)
    massive_client = MassiveClient(config.massive_api_key)
    
    # 1. Scan for high activity
    print("\n🔍 Scanning for high activity tickers via UW...")
    active_tickers = uw_client.scan_high_activity(min_trades=10)
    
    if not active_tickers:
        print("⚠️ No high activity tickers found.")
        # Fallback to a few popular tickers if scan returns nothing (e.g. market closed/quiet)
        active_tickers = [{'ticker': 'SPY'}, {'ticker': 'NVDA'}, {'ticker': 'TSLA'}]
        print(f"   Using fallback list: {[t['ticker'] for t in active_tickers]}")

    print(f"✅ Found {len(active_tickers)} active tickers: {[t['ticker'] for t in active_tickers[:5]]}...")
    
    results = []
    
    # Process top 3 tickers
    for item in active_tickers[:3]:
        ticker = item['ticker']
        print(f"\n📊 Analyzing {ticker}...")
        
        # UW Sentiment
        sentiment = uw_client.analyze_flow_sentiment(ticker)
        print(f"   - UW Sentiment: {sentiment['sentiment']} ({sentiment['confidence']:.2f})")
        print(f"   - Net Premium: ${sentiment['net_premium']:,.2f}")
        
        # Massive Stock Quote (Workaround)
        quote = massive_client.get_stock_quote(ticker)
        if not quote:
            print(f"   ⚠️ Could not fetch quote for {ticker} from Massive.")
            continue
            
        current_price = quote['day']['c']
        print(f"   - Current Price: ${current_price:.2f}")
        
        # Massive Option Chain (Nearest Expiration)
        # Find next Friday expiration
        today = datetime.now()
        days_ahead = 4 - today.weekday() # Friday is 4
        if days_ahead <= 0: 
            days_ahead += 7
        next_friday = (today + timedelta(days=days_ahead)).strftime('%Y-%m-%d')
        
        print(f"   - Fetching chain for expiration >= {next_friday}...")
        chain = massive_client.get_options_chain(ticker, expiration_gte=next_friday, expiration_lte=next_friday)
        
        if not chain:
            # Try getting any chain in next 14 days if exact date fails
            next_14_days = (today + timedelta(days=14)).strftime('%Y-%m-%d')
            chain = massive_client.get_options_chain(ticker, expiration_gte=today.strftime('%Y-%m-%d'), expiration_lte=next_14_days)
            
        if not chain:
            print(f"   ⚠️ No option chain found for {ticker}.")
            continue
            
        # Find ATM option (Strike closest to current price)
        atm_contract = min(chain, key=lambda x: abs(x['strike_price'] - current_price))
        strike = atm_contract['strike_price']
        expiration = atm_contract['expiration_date']
        op_type = atm_contract['contract_type'] # 'call' or 'put'
        
        print(f"   - Selected ATM Contract: {expiration} ${strike} {op_type.upper()}")
        
        # Massive Greeks
        greeks = massive_client.get_greeks(ticker, strike, expiration, op_type)
        
        if greeks:
            iv = greeks.get('implied_volatility', 0.0)
            delta = greeks.get('delta', 0.0)
            gamma = greeks.get('gamma', 0.0)
            
            print(f"   - IV: {iv:.2f}")
            print(f"   - Delta: {delta:.2f}")
            print(f"   - Gamma: {gamma:.4f}")
            
            results.append({
                'ticker': ticker,
                'price': current_price,
                'uw_sentiment': sentiment,
                'atm_contract': {
                    'expiration': expiration,
                    'strike': strike,
                    'type': op_type,
                    'iv': iv,
                    'delta': delta,
                    'gamma': gamma
                }
            })
        else:
            print(f"   ⚠️ Could not fetch Greeks for {ticker}.")

    # Generate Markdown Report
    timestamp = datetime.now().strftime('%Y-%m-%d %H:%M')
    report_lines = [
        f"# 🧪 Toolstack Pressure-Test: UW + Massive Integration",
        f"**Date:** {timestamp}",
        f"",
        "## 🎯 Goal",
        "Verify integration between UnusualWhales (Flow) and Massive (Greeks/IV) to identify high-conviction trade candidates.",
        "",
        "## 📊 Results",
        ""
    ]
    
    for res in results:
        t = res['ticker']
        s = res['uw_sentiment']
        c = res['atm_contract']
        
        report_lines.append(f"### {t} (${res['price']:.2f})")
        report_lines.append(f"- **UW Flow:** {s['sentiment']} (Conf: {s['confidence']:.2f})")
        report_lines.append(f"- **Net Premium:** ${s['net_premium']:,.2f}")
        report_lines.append(f"- **ATM IV:** {c['iv']:.2f}")
        report_lines.append(f"- **Greeks:** Delta {c['delta']:.2f}, Gamma {c['gamma']:.4f}")
        report_lines.append(f"")
        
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
        "2026-02-14"
    )
    os.makedirs(output_dir, exist_ok=True)
    
    filename = "1300_uw_massive_integration.md"
    filepath = os.path.join(output_dir, filename)
    
    with open(filepath, "w") as f:
        f.write("\n".join(report_lines))
        
    print(f"\n✅ Report generated at: {filepath}")

if __name__ == "__main__":
    run_integration_test()
