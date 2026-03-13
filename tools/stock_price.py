#!/usr/bin/env python3
"""
stock_price.py — Fetch live stock price without OpenRouter/web_search dependency.
Uses Yahoo Finance (no API key required).

Usage:
  python3 stock_price.py TSLA
  python3 stock_price.py TSLA --json
"""

import sys
import json
import urllib.request
import urllib.error


def fetch_price(ticker: str) -> dict:
    url = f"https://query1.finance.yahoo.com/v8/finance/chart/{ticker}?interval=1m&range=1d"
    headers = {
        "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36",
        "Accept": "application/json",
    }
    req = urllib.request.Request(url, headers=headers)
    try:
        with urllib.request.urlopen(req, timeout=10) as resp:
            data = json.loads(resp.read())
        result = data["chart"]["result"][0]
        meta = result["meta"]
        price = meta.get("regularMarketPrice") or meta.get("previousClose")
        prev_close = meta.get("previousClose") or meta.get("chartPreviousClose")
        change = price - prev_close if price and prev_close else 0.0
        change_pct = (change / prev_close * 100) if prev_close else 0.0
        return {
            "ticker": ticker.upper(),
            "price": round(price, 2),
            "prev_close": round(prev_close, 2),
            "change": round(change, 2),
            "change_pct": round(change_pct, 2),
            "currency": meta.get("currency", "USD"),
            "market_state": meta.get("marketState", "unknown"),
        }
    except (urllib.error.URLError, KeyError, TypeError, json.JSONDecodeError) as e:
        # Fallback: Yahoo v7 crumb-free endpoint
        try:
            url2 = f"https://query2.finance.yahoo.com/v7/finance/quote?symbols={ticker}"
            req2 = urllib.request.Request(url2, headers=headers)
            with urllib.request.urlopen(req2, timeout=10) as resp:
                data2 = json.loads(resp.read())
            q = data2["quoteResponse"]["result"][0]
            price = q.get("regularMarketPrice", 0)
            prev_close = q.get("regularMarketPreviousClose", price)
            change = price - prev_close
            change_pct = (change / prev_close * 100) if prev_close else 0.0
            return {
                "ticker": ticker.upper(),
                "price": round(price, 2),
                "prev_close": round(prev_close, 2),
                "change": round(change, 2),
                "change_pct": round(change_pct, 2),
                "currency": q.get("currency", "USD"),
                "market_state": q.get("marketState", "unknown"),
            }
        except Exception as e2:
            return {"ticker": ticker.upper(), "error": str(e2)}


def main():
    if len(sys.argv) < 2:
        print("Usage: stock_price.py TICKER [--json]", file=sys.stderr)
        sys.exit(1)
    ticker = sys.argv[1].upper()
    as_json = "--json" in sys.argv

    result = fetch_price(ticker)

    if as_json:
        print(json.dumps(result))
    else:
        if "error" in result:
            print(f"ERROR fetching {ticker}: {result['error']}", file=sys.stderr)
            sys.exit(1)
        sign = "+" if result["change"] >= 0 else ""
        state = result["market_state"]
        print(
            f"{result['ticker']}: ${result['price']} "
            f"({sign}{result['change']} / {sign}{result['change_pct']}%) "
            f"prev_close=${result['prev_close']} [{state}]"
        )


if __name__ == "__main__":
    main()
