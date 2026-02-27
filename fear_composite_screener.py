#!/usr/bin/env python3
"""
fear_composite_screener.py — Multi-source regime scorer
Uses ONLY free, no-key-required APIs. Deployable immediately.
"""
import requests, json, sys
from datetime import datetime, timedelta

def get_crypto_fg():
    r = requests.get("https://api.alternative.me/fng/?limit=7", timeout=10)
    data = r.json()["data"]
    current = int(data[0]["value"])
    week = [int(d["value"]) for d in data]
    consecutive_extreme = sum(1 for v in week if v < 25)
    return current, consecutive_extreme, week

def get_treasury_rates():
    r = requests.get(
        "https://api.fiscaldata.treasury.gov/services/api/fiscal_service/"
        "v2/accounting/od/avg_interest_rates?sort=-record_date&page[size]=20",
        timeout=10
    )
    latest_date = r.json()["data"][0]["record_date"]
    rates = {}
    for row in r.json()["data"]:
        if row["record_date"] == latest_date:
            rates[row["security_desc"]] = float(row["avg_interest_rate_amt"])
    return rates, latest_date

def get_insider_purchases(days=7):
    start = (datetime.now() - timedelta(days=days)).strftime("%Y-%m-%d")
    end = datetime.now().strftime("%Y-%m-%d")
    r = requests.get(
        f"https://efts.sec.gov/LATEST/search-index?q=%22purchase%22&forms=4"
        f"&dateRange=custom&startdt={start}&enddt={end}",
        headers={"User-Agent": "ProtelynxAI contact@protelynx.ai"},
        timeout=10
    )
    return r.json()["hits"]["total"]["value"]

def get_crypto_market():
    r = requests.get("https://api.coingecko.com/api/v3/global", timeout=10)
    d = r.json()["data"]
    return {
        "mcap_t": d["total_market_cap"]["usd"] / 1e12,
        "btc_dom": d["market_cap_percentage"]["btc"],
        "vol_b": d["total_volume"]["usd"] / 1e9,
        "change_24h": d["market_cap_change_percentage_24h_usd"],
    }

def get_deribit_dvol():
    r = requests.get(
        "https://www.deribit.com/api/v2/public/get_index_price?index_name=btc_usd",
        timeout=10
    )
    btc = r.json()["result"]["index_price"]
    ts_now = int(datetime.now().timestamp() * 1000)
    r2 = requests.get(
        f"https://www.deribit.com/api/v2/public/get_volatility_index_data?"
        f"currency=BTC&resolution=3600&start_timestamp={ts_now - 86400000}&end_timestamp={ts_now}",
        timeout=10
    )
    dvol_data = r2.json()["result"]["data"]
    dvol = dvol_data[-1][4] if dvol_data else None
    return btc, dvol

def run():
    print("=" * 60)
    print(f"FEAR COMPOSITE SCREENER — {datetime.now().strftime('%Y-%m-%d %H:%M ET')}")
    print("=" * 60)

    # 1. Crypto Fear & Greed
    cfg, consecutive, week = get_crypto_fg()
    cfg_score = (50 - cfg) / 50  # Contrarian: fear = bullish
    print(f"\n📊 Crypto F&G: {cfg} (Extreme Fear) | {consecutive}/7 days extreme | Week: {week}")

    # 2. BTC + DVOL
    btc, dvol = get_deribit_dvol()
    print(f"₿ BTC: ${btc:,.2f} | DVOL: {dvol:.1f}%")

    # 3. Crypto market
    cm = get_crypto_market()
    print(f"🌐 Crypto Mcap: ${cm['mcap_t']:.2f}T | BTC Dom: {cm['btc_dom']:.1f}% | 24h Δ: {cm['change_24h']:+.2f}%")

    # 4. Treasury
    rates, rate_date = get_treasury_rates()
    bills = rates.get("Treasury Bills", 0)
    notes = rates.get("Treasury Notes", 0)
    spread = notes - bills
    print(f"🏛️ Treasury ({rate_date}): Bills {bills:.3f}% | Notes {notes:.3f}% | Spread: {spread:+.3f}%")

    # 5. Insider purchases
    purchases = get_insider_purchases()
    insider_score = min(1.0, max(0, (purchases - 150) / 200))
    print(f"📋 SEC Form 4 Purchases (7d): {purchases} | Score: {insider_score:.2f}")

    # Composite
    curve_score = max(-1, min(1, spread * 3))
    composite = (
        cfg_score * 0.20 +
        insider_score * 0.25 +
        curve_score * 0.20 +
        (cm["change_24h"] / 10) * 0.15 +
        ((60 - (dvol or 60)) / 30) * 0.20
    )

    if composite > 0.3 and cfg < 15:
        regime = "CRISIS_CONTRARIAN"
        sizing = "2.0x"
    elif composite > 0.15:
        regime = "FEAR_ACCUMULATION"
        sizing = "1.5x"
    elif composite > -0.05:
        regime = "NEUTRAL"
        sizing = "1.0x"
    else:
        regime = "RISK_OFF"
        sizing = "0.5x"

    print(f"\n{'='*60}")
    print(f"COMPOSITE: {composite:+.3f} | REGIME: {regime} | SIZING: {sizing}")
    print(f"{'='*60}")
    return {"composite": composite, "regime": regime, "sizing": sizing}

if __name__ == "__main__":
    run()
