import sys
import os
import json
from datetime import datetime

# Allow local imports
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from massive_client import MassiveClient
from unusual_whales import UnusualWhalesClient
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

# API Keys (prefer env vars; never hardcode secrets in source)
MASSIVE_API_KEY = os.getenv("MASSIVE_API_KEY")
UW_API_KEY = (
    os.getenv("UNUSUAL_WHALES_API_KEY")
    or os.getenv("UNUSUALWHALES_API_KEY")
    or os.getenv("UNUSUAL_WHALES_KEY")
)


def scan_market():
    logger = setup_logger(name="hourly_market_scan")

    if not MASSIVE_API_KEY or not UW_API_KEY:
        logger.error(
            "Missing API key(s). Set MASSIVE_API_KEY and UNUSUAL_WHALES_API_KEY env vars "
            "(or in trading/.env or ~/.openclaw/trading.env)."
        )
        return {"error": "missing_api_keys"}

    # Prevent overlapping cron runs (common if a run stalls / API slows down)
    base_dir = os.path.dirname(os.path.abspath(__file__))
    lock_path = os.path.join(base_dir, "logs", "locks", "hourly_market_scan.lock")

    try:
        with file_lock(lock_path, timeout_s=0.0):
            return _scan_market_inner(logger)
    except LockBusy as e:
        logger.warning(str(e) + " (skipping run)")
        return {"skipped": True, "reason": str(e)}


def _scan_market_inner(logger):
    # Initialize Clients
    massive = MassiveClient(api_key=MASSIVE_API_KEY)
    uw = UnusualWhalesClient(api_key=UW_API_KEY)

    # Tickers to monitor (Added COIN for Elite Strategy focus)
    tickers = ["SPY", "QQQ", "RSP", "XLE", "XLK", "XLI", "XOM", "ORCL", "COIN", "VIX"]

    data: dict[str, dict] = {}

    logger.info("--- Market Scan ---")

    # 1) Price Data & Momentum
    for t in tickers:
        try:
            quote = massive.get_stock_quote(t)
            if quote and "day" in quote and quote["day"]:
                price = quote["day"].get("c") or 0
                open_price = quote["day"].get("o") or 0
                change_pct = ((price - open_price) / open_price) * 100 if open_price else 0
                volume = quote["day"].get("v") or 0
                data[t] = {"price": float(price), "change_pct": float(change_pct), "volume": int(volume)}
            else:
                data[t] = {"price": 0.0, "change_pct": 0.0, "volume": 0}
        except Exception as e:
            logger.exception(f"Error fetching {t}: {e}")
            data[t] = {"price": 0.0, "change_pct": 0.0, "volume": 0, "error": str(e)}

    # 2) Rotation Signals
    logger.info("--- Current Prices & Changes ---")
    for t, info in data.items():
        logger.info(f"{t}: ${info['price']:.2f} ({info['change_pct']:.2f}%) Volume: {info['volume']}")

    rsp = data.get("RSP", {}).get("price", 0)
    spy = data.get("SPY", {}).get("price", 0)
    xle = data.get("XLE", {}).get("price", 0)
    xlk = data.get("XLK", {}).get("price", 0)

    rsp_spy_ratio = (rsp / spy) if spy else 0
    xle_xlk_ratio = (xle / xlk) if xlk else 0

    logger.info(f"RSP/SPY Ratio: {rsp_spy_ratio:.4f}")
    logger.info(f"XLE/XLK Ratio: {xle_xlk_ratio:.4f}")

    # 3) Unusual Flow & Sentiment
    logger.info("--- Flow Analysis ---")
    flow = {}
    alerts = []
    for t in ["SPY", "QQQ", "ORCL", "XOM", "XLI", "COIN"]:
        try:
            sentiment = uw.analyze_flow_sentiment(t)
            flow[t] = sentiment
            logger.info(f"{t}: {sentiment}")

            # Elite Strategy Checks
            if t == "COIN":
                if sentiment.get("sentiment") == "BEARISH" and data.get("COIN", {}).get("change_pct", 0) > 0.5:
                    alerts.append(
                        {
                            "ticker": "COIN",
                            "type": "strategy_alert",
                            "reason": "Bearish flow + price bounce >0.5%",
                            "change_pct": data["COIN"]["change_pct"],
                            "sentiment": sentiment,
                        }
                    )
                elif sentiment.get("sentiment") == "BULLISH":
                    alerts.append(
                        {
                            "ticker": "COIN",
                            "type": "strategy_warning",
                            "reason": "Flow is bullish; short-call strategy risk",
                            "sentiment": sentiment,
                        }
                    )

        except Exception as e:
            logger.exception(f"Error checking flow for {t}: {e}")
            flow[t] = {"error": str(e)}

    # 4) Breakout Candidates
    breakouts = []
    for t, info in data.items():
        if abs(info.get("change_pct", 0)) > 1.0:
            breakouts.append({"ticker": t, "change_pct": info["change_pct"]})

    if breakouts:
        logger.info("--- Breakout Candidates ---")
        for b in breakouts:
            logger.info(f"{b['ticker']} is moving! {b['change_pct']:.2f}%")

    result = {
        "ts": datetime.now().isoformat(),
        "prices": data,
        "ratios": {"rsp_spy": rsp_spy_ratio, "xle_xlk": xle_xlk_ratio},
        "flow": flow,
        "breakouts": breakouts,
        "alerts": alerts,
    }

    # Persist latest JSON for downstream consumers / debugging
    base_dir = os.path.dirname(os.path.abspath(__file__))
    out_path = os.path.join(base_dir, "logs", "market_scan_latest.json")
    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    with open(out_path, "w") as f:
        json.dump(result, f, indent=2)

    logger.info(f"Wrote: {out_path}")

    # Ensure we emit at least one HTTP metrics snapshot per run (even if < flush thresholds)
    try:
        massive.flush_metrics()
        uw.flush_metrics()
    except Exception:
        pass

    return result


if __name__ == "__main__":
    scan_market()
