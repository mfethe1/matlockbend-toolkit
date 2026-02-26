
import os
import requests
from config import config

def test_massive():
    api_key = config.massive_api_key
    print(f"Testing Massive API with key ending in ...{api_key[-4:]}")
    
    # Test 1: Ticker Details (usually free/basic)
    url = f"https://api.massive.com/v3/reference/tickers/SPY"
    params = {"apiKey": api_key}
    print(f"GET {url}")
    try:
        resp = requests.get(url, params=params, timeout=10)
        print(f"Status: {resp.status_code}")
        if resp.status_code == 200:
            print("Success (Ticker Details)")
        else:
            print(f"Error: {resp.text[:200]}")
    except Exception as e:
        print(f"Exception: {e}")

    # Test 2: Snapshot (the one reported failing)
    url = f"https://api.massive.com/v2/snapshot/locale/us/markets/stocks/tickers/SPY"
    print(f"GET {url}")
    try:
        resp = requests.get(url, params=params, timeout=10)
        print(f"Status: {resp.status_code}")
        if resp.status_code == 200:
            print("Success (Snapshot)")
        else:
            print(f"Error: {resp.text[:200]}")
    except Exception as e:
        print(f"Exception: {e}")

if __name__ == "__main__":
    test_massive()
