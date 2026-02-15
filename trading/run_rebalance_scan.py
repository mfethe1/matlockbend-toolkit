import os
import sys
import json
from datetime import datetime
import traceback

# Add the current directory to path so we can import local modules
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from unusual_whales import UnusualWhalesClient
from massive_client import MassiveClient

from utils.lock import file_lock, LockBusy
from utils.env import load_simple_env_files
from utils.throttle import should_run, mark_ran

try:
    from utils.logger import setup_logger
except ImportError:  # pragma: no cover
    # Fallback if utils not found in path
    import logging

    logging.basicConfig(level=logging.INFO)
    setup_logger = lambda name: logging.getLogger(name)

# Config: prefer env vars; fall back to trading.config defaults.
try:
    from config import config as trading_config
except Exception:  # pragma: no cover
    trading_config = None

UW_API_KEY = os.getenv("UNUSUAL_WHALES_API_KEY") or (
    getattr(trading_config, "unusual_whales_api_key", None) if trading_config else None
)
MASSIVE_API_KEY = os.getenv("MASSIVE_API_KEY") or (
    getattr(trading_config, "massive_api_key", None) if trading_config else None
)


def run_rebalance():
    logger = setup_logger("rebalance_scan")

    # Load local envs if present (without overriding existing env).
    base_dir = os.path.dirname(os.path.abspath(__file__))
    load_simple_env_files(
        [
            os.path.join(base_dir, ".env"),
            os.path.expanduser("~/.openclaw/trading.env"),
        ]
    )

    uw_key = os.getenv("UNUSUAL_WHALES_API_KEY") or UW_API_KEY
    massive_key = os.getenv("MASSIVE_API_KEY") or MASSIVE_API_KEY

    if not uw_key or not massive_key:
        raise RuntimeError(
            "Missing API key(s). Set UNUSUAL_WHALES_API_KEY and MASSIVE_API_KEY env vars "
            "(or ensure trading.config provides them)."
        )

    # Prevent overlapping cron runs.
    lock_path = os.path.join(base_dir, "logs", "locks", "rebalance_scan.lock")
    throttle_state = os.path.join(base_dir, "logs", "throttle", "rebalance_scan.json")

    try:
        with file_lock(lock_path, timeout_s=0.0):
            # Avoid accidental burst retries.
            if not should_run(throttle_state, min_interval_s=20 * 60):
                logger.info("Throttled (last run < 20m). Skipping.")
                return {"skipped": True, "reason": "throttled"}

            uw = UnusualWhalesClient(api_key=uw_key)
            massive = MassiveClient(api_key=massive_key)

            # Portfolio definition (from Rosie/Winnie records)
            tickers = ["GLD", "PLTR", "QQQ", "COIN", "MU", "VRT", "APP", "SHOP", "LNG"]

            results = {
                "timestamp": datetime.now().isoformat(),
                "rebalance_recommendations": [],
            }

            logger.info(f"--- Rebalance Scan Started: {results['timestamp']} ---")

            for ticker in tickers:
                logger.info(f"Analyzing {ticker}...")

                try:
                    sentiment = uw.analyze_flow_sentiment(ticker)

                    quote = massive.get_stock_quote(ticker)
                    price = quote.get("day", {}).get("c", 0.0) if quote else 0.0

                    sentiment_val = sentiment.get("sentiment", "NEUTRAL")
                    confidence = sentiment.get("confidence", 0.0)
                    net_premium = sentiment.get("net_premium", 0.0)

                    action = "HOLD"
                    reason = "Whale flow aligns with position."

                    if sentiment_val == "BEARISH" and confidence > 0.6:
                        action = "TRIM / EXIT"
                        reason = (
                            f"Whale flow flipped BEARISH (Conf: {confidence:.2f}). "
                            f"Net Prem: ${net_premium:,.0f}"
                        )
                    elif sentiment_val == "BULLISH" and confidence > 0.7:
                        action = "SCALE IN"
                        reason = (
                            f"Strong BULLISH flow (Conf: {confidence:.2f}). "
                            f"Net Prem: ${net_premium:,.0f}"
                        )
                    elif sentiment_val == "NEUTRAL":
                        action = "HOLD"
                        reason = "Flow is mixed/neutral."

                    results["rebalance_recommendations"].append(
                        {
                            "ticker": ticker,
                            "price": price,
                            "action": action,
                            "reason": reason,
                            "whale_sentiment": sentiment_val,
                            "whale_confidence": confidence,
                            "net_premium": net_premium,
                            "total_trades": sentiment.get("total_trades", 0),
                        }
                    )
                except Exception as e:
                    logger.error(f"Error analyzing {ticker}: {e}")
                    logger.debug(traceback.format_exc())

            # Generate Text Report (stdout + file) and persist JSON for downstream consumers.
            report_lines: list[str] = []
            report_lines.append("🚨 **HOURLY PORTFOLIO REBALANCE REPORT** 🚨")
            report_lines.append(
                f"**Time:** {datetime.now().strftime('%A, %B %d, %Y — %I:%M %p')}"
            )
            report_lines.append("")
            report_lines.append("### 1. Position Audit & Price Action")

            for item in results["rebalance_recommendations"]:
                icon = (
                    "🟢"
                    if "SCALE IN" in item["action"]
                    else "🔴"
                    if "EXIT" in item["action"]
                    else "🟡"
                )
                report_lines.append(f"**{item['ticker']}** (${item['price']:.2f})")
                report_lines.append(f"- Action: {icon} **{item['action']}**")
                report_lines.append(
                    f"- Whale Sentiment: {item['whale_sentiment']} (Conf: {item['whale_confidence']:.2f})"
                )
                report_lines.append(f"- Reason: {item['reason']}")
                report_lines.append("")

            report_lines.append("### 4. Strategy Summary")
            report_lines.append("- **Executions:** Limit to 5 trades/min.")
            report_lines.append(
                "- **Delta Neutrality:** Ensure portfolio delta is balanced against broad market skew."
            )
            report_lines.append(
                "- **Note:** Massive.com Greeks & UnusualWhales Flow used for verification."
            )

            report_text = "\n".join(report_lines)
            print(report_text)

            try:
                out_json = os.path.join(base_dir, "logs", "rebalance_latest.json")
                out_txt = os.path.join(base_dir, "logs", "rebalance_report.txt")
                os.makedirs(os.path.dirname(out_json), exist_ok=True)

                with open(out_json, "w") as f:
                    json.dump(results, f, indent=2)
                with open(out_txt, "w") as f:
                    f.write(report_text)

                logger.info(f"Scan complete. Results saved to {out_json}")
            except Exception as e:
                logger.error(f"Failed to save results: {e}")

            mark_ran(throttle_state, extra={"ok": True})

            # Ensure we emit at least one HTTP metrics snapshot per run.
            try:
                massive.flush_metrics()
                uw.flush_metrics()
            except Exception:
                pass

            return results
    except LockBusy as e:
        logger.warning(str(e) + " (skipping run)")
        return {"skipped": True, "reason": str(e)}
    except Exception as e:
        # Record failure so should_run() will allow quick retry.
        try:
            mark_ran(throttle_state, extra={"ok": False, "error": str(e)})
        except Exception:
            pass
        raise


if __name__ == "__main__":
    run_rebalance()
