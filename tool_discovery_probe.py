
import requests
import os
import json
import time

def test_alternative_me_fng():
    print("\n--- Testing Alternative.me Crypto Fear & Greed (Free) ---")
    try:
        url = "https://api.alternative.me/fng/?limit=1"
        r = requests.get(url, timeout=5)
        if r.status_code == 200:
            data = r.json()
            print(f"✅ Crypto F&G: {data['data'][0]['value']} ({data['data'][0]['value_classification']})")
        else:
            print(f"❌ Crypto F&G: {r.status_code}")
    except Exception as e:
        print(f"❌ Crypto F&G Error: {e}")

def test_coingecko_global():
    print("\n--- Testing CoinGecko Global (Free) ---")
    try:
        url = "https://api.coingecko.com/api/v3/global"
        r = requests.get(url, timeout=5)
        if r.status_code == 200:
            data = r.json()
            mcap = data['data']['total_market_cap']['usd']
            print(f"✅ CoinGecko Global Cap: ${mcap:,.0f}")
        else:
            print(f"❌ CoinGecko Global: {r.status_code}")
    except Exception as e:
        print(f"❌ CoinGecko Global Error: {e}")

def test_coingecko_derivatives():
    print("\n--- Testing CoinGecko Derivatives (Free) ---")
    try:
        url = "https://api.coingecko.com/api/v3/derivatives"
        r = requests.get(url, timeout=5)
        if r.status_code == 200:
            data = r.json()
            # Just grab the first entry as sample
            if len(data) > 0:
                print(f"✅ CoinGecko Derivatives (Sample): {data[0]['market']} - Open Interest BTC: {data[0].get('open_interest_btc', 'N/A')}")
            else:
                print("⚠️ CoinGecko Derivatives: Empty list")
        else:
            print(f"❌ CoinGecko Derivatives: {r.status_code}")
    except Exception as e:
        print(f"❌ CoinGecko Derivatives Error: {e}")

def test_bybit_public():
    print("\n--- Testing Bybit Public (Free) ---")
    try:
        # Bybit V5 Market Tickers
        url = "https://api.bybit.com/v5/market/tickers?category=linear&symbol=BTCUSDT"
        r = requests.get(url, timeout=5)
        if r.status_code == 200:
            data = r.json()
            if data['retCode'] == 0:
                ticker = data['result']['list'][0]
                print(f"✅ Bybit Funding (BTCUSDT): {ticker.get('fundingRate')} (Next: {ticker.get('nextFundingTime')})")
                print(f"✅ Bybit Open Interest: {ticker.get('openInterest')}")
            else:
                print(f"❌ Bybit Error: {data['retMsg']}")
        else:
            print(f"❌ Bybit HTTP: {r.status_code}")
    except Exception as e:
        print(f"❌ Bybit Error: {e}")

def test_kraken_public():
    print("\n--- Testing Kraken Public (Free) ---")
    try:
        url = "https://api.kraken.com/0/public/Ticker?pair=XBTUSD"
        r = requests.get(url, timeout=5)
        if r.status_code == 200:
            data = r.json()
            if not data['error']:
                # Kraken format is weird, XBTUSD usually XXBTZUSD
                pair = list(data['result'].keys())[0]
                val = data['result'][pair]['c'][0]
                print(f"✅ Kraken Ticker ({pair}): {val}")
            else:
                print(f"❌ Kraken Error: {data['error']}")
        else:
            print(f"❌ Kraken HTTP: {r.status_code}")
    except Exception as e:
        print(f"❌ Kraken Error: {e}")

if __name__ == "__main__":
    test_alternative_me_fng()
    test_coingecko_global()
    test_coingecko_derivatives()
    test_bybit_public()
    test_kraken_public()
