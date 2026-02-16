import sys
import os
import json
from datetime import datetime

# Allow local imports when invoked from repo root or from this folder
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from unusual_whales import UnusualWhalesClient
from flow_scoring import scored_candidate
from utils.lock import file_lock, LockBusy
from utils.logger import setup_logger
from utils.env import load_simple_env_files
from utils.throttle import should_run, mark_ran


_base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
load_simple_env_files([
    os.path.join(_base_dir, ".env"),
    os.path.expanduser("~/.openclaw/trading.env"),
])

UW_API_KEY = (
    os.getenv("UNUSUAL_WHALES_API_KEY")
    or os.getenv("UNUSUALWHALES_API_KEY")
    or os.getenv("UNUSUAL_WHALES_KEY")
)


def main():
    logger = setup_logger(name="run_uw_scan")

    if not UW_API_KEY:
        logger.error(
            "Missing UNUSUAL_WHALES_API_KEY (or UNUSUALWHALES_API_KEY). "
            "Set it in env or in trading/.env or ~/.openclaw/trading.env."
        )
        return {"error": "missing_api_key"}

    # Prevent overlap + throttle (useful when run manually or via retries)
    lock_path = os.path.join(_base_dir, "logs", "locks", "run_uw_scan.lock")
    throttle_state = os.path.join(_base_dir, "logs", "throttle", "run_uw_scan.json")

    try:
        with file_lock(lock_path, timeout_s=0.0):
            if not should_run(throttle_state, min_interval_s=10 * 60):
                logger.info("Throttled (last run < 10m). Skipping.")
                return {"skipped": True, "reason": "throttled"}

            client = UnusualWhalesClient(api_key=UW_API_KEY)

            tickers = ["SPY", "QQQ", "RSP", "XLE", "XLK", "ORCL", "XLI", "XOM"]
            results = {}

            logger.info(f"Scanning {len(tickers)} tickers for Unusual Whales flow...")
            for ticker in tickers:
                sentiment = client.analyze_flow_sentiment(ticker)
                results[ticker] = sentiment
                logger.info(
                    f"[{ticker}] Sentiment: {sentiment.get('sentiment')} | "
                    f"Confidence: {float(sentiment.get('confidence') or 0):.2f}"
                )

            whales = client.get_whale_trades(min_premium=250000)
            logger.info(f"Fetched {len(whales)} whale trades (> $250k premium)")

            # Rank whale trades into "candidates" with a simple heuristic score.
            candidates = []
            for tr in whales:
                try:
                    candidates.append(scored_candidate(tr))
                except Exception as e:
                    logger.debug(f"Failed to score trade: {e}")
            candidates.sort(key=lambda x: float(x.get("score") or 0.0), reverse=True)

            output = {
                "ts": datetime.now().isoformat(),
                "ticker_sentiment": results,
                "massive_whales": whales[:10],  # keep it small
                "whale_candidates": candidates[:15],
            }

            out_path = os.path.join(_base_dir, "market-research", "uw_scan_latest.json")
            os.makedirs(os.path.dirname(out_path), exist_ok=True)
            with open(out_path, "w") as f:
                json.dump(output, f, indent=2)
            logger.info(f"Wrote: {out_path}")

            mark_ran(throttle_state, extra={"ok": True})
            return output

    except LockBusy as e:
        logger.warning(str(e) + " (skipping run)")
        return {"skipped": True, "reason": str(e)}


if __name__ == "__main__":
    main()
