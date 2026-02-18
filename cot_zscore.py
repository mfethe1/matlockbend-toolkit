import requests
import statistics
import json
import sys
from datetime import datetime

# Socrata Endpoint for CFTC Legacy Report (srt6-5q2f)
# No API key needed for public read
URL = "https://publicreporting.cftc.gov/resource/srt6-5q2f.json"

def get_cot_zscore(market_name="CHICAGO BOARD OF TRADE", commodity="WHEAT"):
    # Filter query: fetch last 30 records for specific market
    # Note: Market names are tricky, exact match required or LIKE
    # Try a broad search first
    
    # Constructing a SQL-like query for Socrata
    # commodity_name is usually uppercase e.g. "WHEAT", "CRUDE OIL", "GOLD"
    where_clause = f"commodity_name='{commodity}'"
    
    params = {
        "$where": where_clause,
        "$order": "report_date_as_yyyy_mm_dd DESC",
        "$limit": 30
    }
    
    try:
        r = requests.get(URL, params=params, timeout=10)
        r.raise_for_status()
        data = r.json()
    except Exception as e:
        return {"error": str(e)}

    if not data:
        return {"error": "No data found"}

    # Extract Net Non-Commercial Positioning (Speculators)
    # Fields: noncomm_positions_long_all, noncomm_positions_short_all
    
    nets = []
    dates = []
    
    for row in data:
        try:
            longs = float(row.get('noncomm_positions_long_all', 0))
            shorts = float(row.get('noncomm_positions_short_all', 0))
            net = longs - shorts
            nets.append(net)
            dates.append(row.get('report_date_as_yyyy_mm_dd'))
        except (ValueError, TypeError):
            continue

    if len(nets) < 10:
        return {"error": f"Insufficient data points: {len(nets)}"}

    # Calculate statistics (using the full window retrieved)
    current_net = nets[0]
    mean = statistics.mean(nets)
    stdev = statistics.stdev(nets) if len(nets) > 1 else 1.0
    
    z_score = (current_net - mean) / stdev if stdev != 0 else 0.0
    
    # Percentile rank (approximate)
    sorted_nets = sorted(nets)
    rank = sum(1 for n in nets if n < current_net) / len(nets)

    return {
        "market": f"{commodity}",
        "latest_date": dates[0],
        "net_position": current_net,
        "z_score_6mo": round(z_score, 2),
        "percentile_6mo": round(rank, 2),
        "raw_long": float(data[0].get('noncomm_positions_long_all', 0)),
        "raw_short": float(data[0].get('noncomm_positions_short_all', 0))
    }

if __name__ == "__main__":
    # Test with a few major assets
    assets = ["WHEAT", "GOLD", "CRUDE OIL", "BITCOIN"]
    results = {}
    for a in assets:
        results[a] = get_cot_zscore(commodity=a)
    
    print(json.dumps(results, indent=2))
