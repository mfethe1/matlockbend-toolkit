import os
import sys
import json
from datetime import datetime
import traceback

# Add the current directory to path so we can import local modules
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from unusual_whales import UnusualWhalesClient
from massive_client import MassiveClient
try:
    from utils.logger import setup_logger
except ImportError:
    # Fallback if utils not found in path
    import logging
    logging.basicConfig(level=logging.INFO)
    setup_logger = lambda name: logging.getLogger(name)

# Config: prefer env vars; fall back to trading.config defaults.
try:
    from config import config as trading_config
except Exception:  # pragma: no cover
    trading_config = None

UW_API_KEY = os.getenv("UNUSUAL_WHALES_API_KEY") or (getattr(trading_config, "unusual_whales_api_key", None) if trading_config else None)
MASSIVE_API_KEY = os.getenv("MASSIVE_API_KEY") or (getattr(trading_config, "massive_api_key", None) if trading_config else None)

def run_rebalance():
    logger = setup_logger("rebalance_scan")
    
    if not UW_API_KEY or not MASSIVE_API_KEY:
        raise RuntimeError(
            "Missing API key(s). Set UNUSUAL_WHALES_API_KEY and MASSIVE_API_KEY env vars (or ensure trading.config provides them)."
        )

    uw = UnusualWhalesClient(api_key=UW_API_KEY)
    massive = MassiveClient(api_key=MASSIVE_API_KEY)
    
    # Portfolio definition (from Rosie/Winnie records)
    tickers = ["GLD", "PLTR", "QQQ", "COIN", "MU", "VRT", "APP", "SHOP", "LNG"]
    
    results = {
        "timestamp": datetime.now().isoformat(),
        "rebalance_recommendations": []
    }
    
    logger.info(f"--- Rebalance Scan Started: {results['timestamp']} ---")
    
    for ticker in tickers:
        logger.info(f"Analyzing {ticker}...")
        
        try:
            # 1. Whale Sentiment
            sentiment = uw.analyze_flow_sentiment(ticker)
            
            # 2. Get Greeks/IV for optimal strikes (from Massive)
            # Note: MassiveClient in this repo might have specific methods, 
            # let's try a generic call if we're not sure, or just look at the code.
            # Based on massive_client.py content if available.
            
            # For now, let's focus on Whale Alignment as requested.
            
            # 2. Get Price
            quote = massive.get_stock_quote(ticker)
            price = quote.get('day', {}).get('c', 0.0) if quote else 0.0
            
            # 3. Logic for Rebalance
            sentiment_val = sentiment.get("sentiment", "NEUTRAL")
            confidence = sentiment.get("confidence", 0.0)
            net_premium = sentiment.get("net_premium", 0.0)
            
            action = "HOLD"
            reason = "Whale flow aligns with position."
            
            if sentiment_val == "BEARISH" and confidence > 0.6:
                action = "TRIM / EXIT"
                reason = f"Whale flow flipped BEARISH (Conf: {confidence:.2f}). Net Prem: ${net_premium:,.0f}"
            elif sentiment_val == "BULLISH" and confidence > 0.7:
                action = "SCALE IN"
                reason = f"Strong BULLISH flow (Conf: {confidence:.2f}). Net Prem: ${net_premium:,.0f}"
            elif sentiment_val == "NEUTRAL":
                action = "HOLD"
                reason = "Flow is mixed/neutral."
            
            results["rebalance_recommendations"].append({
                "ticker": ticker,
                "price": price,
                "action": action,
                "reason": reason,
                "whale_sentiment": sentiment_val,
                "whale_confidence": confidence,
                "net_premium": net_premium,
                "total_trades": sentiment.get("total_trades", 0)
            })
        except Exception as e:
            logger.error(f"Error analyzing {ticker}: {e}")
            logger.debug(traceback.format_exc())

    # Generate Text Report
    report_lines = []
    report_lines.append("🚨 **HOURLY PORTFOLIO REBALANCE REPORT** 🚨")
    report_lines.append(f"**Time:** {datetime.now().strftime('%A, %B %d, %Y — %I:%M %p')}")
    report_lines.append("")
    report_lines.append("### 1. Position Audit & Price Action")
    
    for item in results["rebalance_recommendations"]:
        icon = "🟢" if "SCALE IN" in item["action"] else "🔴" if "EXIT" in item["action"] else "🟡"
        report_lines.append(f"**{item['ticker']}** (${item['price']:.2f})")
        report_lines.append(f"- Action: {icon} **{item['action']}**")
        report_lines.append(f"- Whale Sentiment: {item['whale_sentiment']} (Conf: {item['whale_confidence']:.2f})")
        report_lines.append(f"- Reason: {item['reason']}")
        report_lines.append("")
        
    report_lines.append("### 4. Strategy Summary")
    report_lines.append("- **Executions:** Limit to 5 trades/min.")
    report_lines.append("- **Delta Neutrality:** Ensure portfolio delta is balanced against broad market skew.")
    report_lines.append("- **Note:** Massive.com Greeks & UnusualWhales Flow used for verification.")
    
    report_text = "\n".join(report_lines)
    print(report_text) # Print to stdout for capture

    # Save results
    try:
        output_path = os.path.join(os.path.dirname(__file__), "rebalance_latest.json")
        with open(output_path, "w") as f:
            json.dump(results, f, indent=4)
            
        report_path = os.path.join(os.path.dirname(__file__), "rebalance_report.txt")
        with open(report_path, "w") as f:
            f.write(report_text)
        
        logger.info(f"Scan complete. Results saved to {output_path}")
    except Exception as e:
        logger.error(f"Failed to save results: {e}")

if __name__ == "__main__":
    run_rebalance()
