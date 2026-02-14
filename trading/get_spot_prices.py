import sys
import os
sys.path.append(os.path.dirname(os.path.abspath(__file__)))
from massive_client import MassiveClient
import json

try:
    from config import config as trading_config
except Exception:  # pragma: no cover
    trading_config = None

MASSIVE_API_KEY = os.getenv("MASSIVE_API_KEY") or (getattr(trading_config, "massive_api_key", None) if trading_config else None)

def get_prices():
    if not MASSIVE_API_KEY:
        raise RuntimeError(
            "Missing MASSIVE_API_KEY. Set env var MASSIVE_API_KEY (or ensure trading.config provides it)."
        )
    massive = MassiveClient(api_key=MASSIVE_API_KEY)
    tickers = ["GLD", "PLTR", "QQQ", "COIN", "MU", "VRT", "APP", "SHOP", "LNG"]
    prices = {}
    for t in tickers:
        quote = massive.get_stock_quote(t)
        if quote:
            prices[t] = quote['day']['c']
        else:
            prices[t] = 0.0
    print(json.dumps(prices))

if __name__ == "__main__":
    get_prices()
