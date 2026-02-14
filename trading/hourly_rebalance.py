import os
import sys
import json
from datetime import datetime

# Add the current directory to path so we can import local modules
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from unusual_whales import UnusualWhalesClient
from massive_client import MassiveClient
from utils.lock import file_lock, LockBusy
from utils.logger import setup_logger

def _load_simple_env(path: str) -> None:
    """Minimal .env loader (KEY=VALUE per line). Does not override existing env vars."""
    try:
        if not os.path.exists(path):
            return
        with open(path, "r") as f:
            for raw in f:
                line = raw.strip()
                if not line or line.startswith("#") or "=" not in line:
                    continue
                k, v = line.split("=", 1)
                k = k.strip()
                v = v.strip().strip('"').strip("'")
                if k and k not in os.environ:
                    os.environ[k] = v
    except Exception:
        return


# Load local envs if present (without overriding existing env).
_base_dir = os.path.dirname(os.path.abspath(__file__))
_load_simple_env(os.path.join(_base_dir, ".env"))
_load_simple_env(os.path.expanduser("~/.openclaw/trading.env"))

# Config: prefer env vars; fall back to trading.config defaults.
try:
    from config import config as trading_config
except Exception:  # pragma: no cover
    trading_config = None

UW_API_KEY = os.getenv("UNUSUAL_WHALES_API_KEY") or (getattr(trading_config, "unusual_whales_api_key", None) if trading_config else None)
MASSIVE_API_KEY = os.getenv("MASSIVE_API_KEY") or (getattr(trading_config, "massive_api_key", None) if trading_config else None)


def run_hourly_rebalance():
    logger = setup_logger(name="hourly_rebalance")

    base_dir = os.path.dirname(os.path.abspath(__file__))
    lock_path = os.path.join(base_dir, "logs", "locks", "hourly_rebalance.lock")

    try:
        with file_lock(lock_path, timeout_s=0.0):
            return _run_hourly_rebalance_inner(logger)
    except LockBusy as e:
        logger.warning(str(e) + " (skipping run)")
        return {"skipped": True, "reason": str(e)}


def _run_hourly_rebalance_inner(logger):
    if not UW_API_KEY or not MASSIVE_API_KEY:
        raise RuntimeError(
            "Missing API key(s). Set UNUSUAL_WHALES_API_KEY and MASSIVE_API_KEY env vars (or ensure trading.config provides them)."
        )

    uw = UnusualWhalesClient(api_key=UW_API_KEY)
    massive = MassiveClient(api_key=MASSIVE_API_KEY)

    positions = ["GLD", "PLTR", "QQQ", "COIN", "MU", "VRT", "APP", "SHOP", "LNG"]

    now = datetime.now()
    report_lines = []
    report_lines.append("🚨 **HOURLY PORTFOLIO REBALANCE REPORT** 🚨")
    report_lines.append(f"**Time:** {now.strftime('%A, %B %d, %Y — %I:%M %p')}")
    report_lines.append("")

    # 1. Position Audit & 2. Price Action
    report_lines.append("### 1. Position Audit & Price Action")

    json_rows = []

    for ticker in positions:
        try:
            quote = massive.get_stock_quote(ticker)
            price = float(quote.get("day", {}).get("c", 0.0)) if quote else 0.0
        except Exception as e:
            logger.exception(f"quote error {ticker}: {e}")
            price = 0.0

        try:
            sentiment = uw.analyze_flow_sentiment(ticker)
        except Exception as e:
            logger.exception(f"flow error {ticker}: {e}")
            sentiment = {"sentiment": "ERROR", "confidence": 0.0, "net_premium": 0.0, "error": str(e)}

        whale_sentiment = sentiment.get("sentiment", "NEUTRAL")
        confidence = float(sentiment.get("confidence", 0.0) or 0.0)
        net_premium = float(sentiment.get("net_premium", 0.0) or 0.0)

        # Logic for Rebalance
        action = "HOLD"
        reason = "Whale flow aligns with position."

        if whale_sentiment == "BEARISH" and confidence > 0.6:
            action = "TRIM / EXIT"
            reason = f"Whale flow flipped BEARISH (Conf: {confidence:.2f}). Net Prem: ${net_premium:,.0f}"
        elif whale_sentiment == "BULLISH" and confidence > 0.7:
            action = "SCALE IN"
            reason = f"Strong BULLISH flow (Conf: {confidence:.2f}). Net Prem: ${net_premium:,.0f}"
        elif whale_sentiment == "NEUTRAL":
            action = "HOLD"
            reason = "Flow is mixed/neutral."

        icon = "🟢" if action == "SCALE IN" else "🔴" if "EXIT" in action else "🟡"

        report_lines.append(f"**{ticker}** (${price:.2f})")
        report_lines.append(f"- Action: {icon} **{action}**")
        report_lines.append(f"- Whale Sentiment: {whale_sentiment} (Conf: {confidence:.2f})")
        report_lines.append(f"- Reason: {reason}")
        report_lines.append("")

        json_rows.append(
            {
                "ticker": ticker,
                "price": price,
                "whale_sentiment": whale_sentiment,
                "confidence": confidence,
                "net_premium": net_premium,
                "action": action,
                "reason": reason,
                "raw": sentiment,
            }
        )

    # 4. Rebalance Strategy Summary
    report_lines.append("### 4. Strategy Summary")
    report_lines.append("Market is currently **Pre-Market** (or just opened).")
    report_lines.append("- **Executions:** Limit to 5 trades/min.")
    report_lines.append("- **Delta Neutrality:** Ensure portfolio delta is balanced against broad market skew.")
    report_lines.append("- **Note:** Massive.com quotes & UnusualWhales flow used for verification.")

    report_md = "\n".join(report_lines)
    print(report_md)

    base_dir = os.path.dirname(os.path.abspath(__file__))
    out_dir = os.path.join(base_dir, "logs", "reports")
    os.makedirs(out_dir, exist_ok=True)

    md_path = os.path.join(out_dir, "hourly_rebalance_latest.md")
    json_path = os.path.join(out_dir, "hourly_rebalance_latest.json")

    with open(md_path, "w") as f:
        f.write(report_md + "\n")

    with open(json_path, "w") as f:
        json.dump({"ts": now.isoformat(), "rows": json_rows}, f, indent=2)

    logger.info(f"Wrote: {md_path}")
    logger.info(f"Wrote: {json_path}")

    return {"ts": now.isoformat(), "md_path": md_path, "json_path": json_path, "rows": json_rows}


if __name__ == "__main__":
    run_hourly_rebalance()
