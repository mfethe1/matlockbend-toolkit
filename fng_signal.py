import requests
import json
import time

def fetch_fng_data():
    """
    Fetches the Crypto Fear & Greed Index from alternative.me.
    Returns the raw data dict or None on failure.
    """
    url = "https://api.alternative.me/fng/?limit=1"
    try:
        response = requests.get(url, timeout=10)
        response.raise_for_status()
        data = response.json()
        if 'data' in data and len(data['data']) > 0:
            return data['data'][0]
        else:
            print("Error: No data found in FNG response")
            return None
    except Exception as e:
        print(f"Error fetching FNG data: {e}")
        return None

def normalize_fng_score(raw_value):
    """
    Normalizes the 0-100 FNG score to a -1.0 (Extreme Fear) to 1.0 (Extreme Greed) range.
    
    Logic:
    - 0   -> -1.0 (Max Fear)
    - 50  ->  0.0 (Neutral)
    - 100 ->  1.0 (Max Greed)
    
    Formula: (value - 50) / 50
    """
    try:
        val = float(raw_value)
        normalized = (val - 50) / 50
        return round(normalized, 2)
    except (ValueError, TypeError):
        return 0.0

def get_signal():
    """
    Main entry point for the signal generator.
    Returns a standardized signal dictionary.
    """
    data = fetch_fng_data()
    if not data:
        return {
            "signal_name": "fear_and_greed_sentiment",
            "status": "error",
            "score": 0.0,
            "raw_value": None,
            "classification": "unknown",
            "timestamp": int(time.time())
        }

    raw_value = data.get('value', 50)
    classification = data.get('value_classification', 'Neutral')
    normalized_score = normalize_fng_score(raw_value)
    
    # Inversion Logic for Trading Signal:
    # Extreme Fear (-1.0) is often a BUY opportunity -> Bullish Signal (+1.0)
    # Extreme Greed (1.0) is often a SELL opportunity -> Bearish Signal (-1.0)
    # Therefore, the *trading signal* is the inverse of the normalized score.
    trading_signal_strength = -normalized_score

    return {
        "signal_name": "fear_and_greed_sentiment",
        "status": "ok",
        "score": trading_signal_strength, # Inverted: +1.0 = Buy (Fear), -1.0 = Sell (Greed)
        "raw_value": int(raw_value),
        "classification": classification,
        "normalized_fng": normalized_score, # The raw sentiment score (-1 to 1)
        "timestamp": int(data.get('timestamp', time.time()))
    }

if __name__ == "__main__":
    signal = get_signal()
    print(json.dumps(signal, indent=2))
