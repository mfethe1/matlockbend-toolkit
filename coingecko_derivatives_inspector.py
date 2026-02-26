#!/usr/bin/env python3
"""
Inspect CoinGecko derivatives exchanges and report which exchanges include open_interest_btc.
"""
import json
import requests

URL = "https://api.coingecko.com/api/v3/derivatives/exchanges"


def to_float(v):
    try:
        if v in (None, "", "null"):
            return 0.0
        return float(v)
    except Exception:
        return 0.0


def main():
    r = requests.get(URL, timeout=20)
    r.raise_for_status()
    data = r.json()

    total = len(data)
    with_oi = []

    for ex in data:
        oi = to_float(ex.get("open_interest_btc"))
        if oi > 0:
            with_oi.append({
                "name": ex.get("name"),
                "id": ex.get("id"),
                "open_interest_btc": oi,
                "trade_volume_24h_btc": to_float(ex.get("trade_volume_24h_btc")),
                "number_of_perpetual_pairs": ex.get("number_of_perpetual_pairs"),
            })

    with_oi.sort(key=lambda x: x["open_interest_btc"], reverse=True)

    report = {
        "source": URL,
        "total_exchanges": total,
        "exchanges_with_open_interest_btc": len(with_oi),
        "coverage_pct": round((len(with_oi) / total) * 100, 2) if total else 0,
        "top_by_open_interest_btc": with_oi[:15],
    }

    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
