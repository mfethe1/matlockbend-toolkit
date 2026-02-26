#!/usr/bin/env python3
"""
cross_tool_correlation.py — Iteration 13: Cross-Tool Correlation Analysis
Collects a snapshot from ALL signal layers simultaneously, then computes
pairwise agreement/disagreement to identify which layers confirm or contradict.

This is the foundation for a rolling correlation matrix and lead-lag analysis.
"""
import requests
import json
import time
import sys
import os
from datetime import datetime

sys.path.append("/home/michael-fethe/.openclaw/workspace")

# ── Layer Collectors (lightweight, each returns float -1..+1 or None) ──

def layer_fng():
    """Crypto Fear & Greed -> contrarian score"""
    try:
        r = requests.get("https://api.alternative.me/fng/?limit=1", timeout=8)
        val = int(r.json()['data'][0]['value'])
        return round((50 - val) / 50.0, 3)  # contrarian
    except:
        return None

def layer_coingecko_momentum():
    """24h market cap change as momentum proxy"""
    try:
        r = requests.get("https://api.coingecko.com/api/v3/global", timeout=8)
        change = r.json()['data']['market_cap_change_percentage_24h_usd']
        return round(max(-1, min(1, change / 5.0)), 3)
    except:
        return None

def layer_deribit_dvol():
    """BTC implied vol change (24h) -> rising vol = bearish, falling = bullish"""
    try:
        now_ms = int(time.time() * 1000)
        url = f"https://www.deribit.com/api/v2/public/get_volatility_index_data?currency=BTC&resolution=3600&start_timestamp={now_ms - 86400000}&end_timestamp={now_ms}"
        r = requests.get(url, timeout=8)
        data = r.json()['result']['data']
        curr, prev = data[-1][4], data[0][4]
        change = curr - prev
        norm = max(-1, min(1, -change / 10.0))  # rising vol = bearish
        return round(norm, 3)
    except:
        return None

def layer_kraken_price_trend():
    """BTC price: compare current to 24h ago -> simple momentum"""
    try:
        r = requests.get("https://api.kraken.com/0/public/OHLC?pair=XBTUSD&interval=1440", timeout=8)
        data = r.json()
        pair = list(data['result'].keys())[0]
        if pair == 'last':
            pair = [k for k in data['result'].keys() if k != 'last'][0]
        candles = data['result'][pair]
        if len(candles) >= 2:
            curr_close = float(candles[-1][4])
            prev_close = float(candles[-2][4])
            pct = (curr_close - prev_close) / prev_close * 100
            return round(max(-1, min(1, pct / 3.0)), 3)
    except:
        pass
    return None

def layer_fed_funds_proxy():
    """FRED 10Y-2Y spread (cached/slow). Positive = expansion, negative = inversion = bearish."""
    try:
        # Use Stooq for quick yield data
        import io, csv
        r = requests.get("https://stooq.com/q/l/?s=10usy.b&f=sd2t2ohlcv&h&e=csv", timeout=8)
        lines = r.text.strip().split('\n')
        if len(lines) >= 2:
            ten_y = float(lines[1].split(',')[4])  # close
            r2 = requests.get("https://stooq.com/q/l/?s=2usy.b&f=sd2t2ohlcv&h&e=csv", timeout=8)
            lines2 = r2.text.strip().split('\n')
            two_y = float(lines2[1].split(',')[4])
            spread = ten_y - two_y
            # Normalize: -1.0 (deeply inverted) to +1.0 (steep curve)
            return round(max(-1, min(1, spread / 2.0)), 3)
    except:
        pass
    return None

# ── Snapshot + Correlation ──

def collect_snapshot():
    layers = {
        "FNG_CONTRARIAN": layer_fng(),
        "CG_MOMENTUM": layer_coingecko_momentum(),
        "DVOL_SIGNAL": layer_deribit_dvol(),
        "PRICE_TREND": layer_kraken_price_trend(),
        "YIELD_CURVE": layer_fed_funds_proxy(),
    }
    return layers

def analyze_agreement(snap):
    """Compute pairwise agreement matrix and net conviction."""
    active = {k: v for k, v in snap.items() if v is not None}
    n = len(active)
    if n < 2:
        return {"error": "Not enough layers active", "active": n}

    keys = list(active.keys())
    vals = list(active.values())

    # Pairwise agreement: same sign = agree, opposite = disagree
    pairs = {}
    agree_count = 0
    disagree_count = 0
    for i in range(n):
        for j in range(i+1, n):
            same_sign = (vals[i] * vals[j]) > 0
            pair_key = f"{keys[i]} x {keys[j]}"
            strength = round(vals[i] * vals[j], 4)  # positive = agreement
            pairs[pair_key] = {"agree": same_sign, "strength": strength}
            if same_sign:
                agree_count += 1
            else:
                disagree_count += 1

    # Net conviction
    avg_score = round(sum(vals) / n, 4)
    direction = "BULLISH" if avg_score > 0.05 else ("BEARISH" if avg_score < -0.05 else "NEUTRAL")

    # Unanimity check
    all_positive = all(v > 0 for v in vals)
    all_negative = all(v < 0 for v in vals)
    unanimous = all_positive or all_negative

    return {
        "active_layers": n,
        "scores": active,
        "avg_score": avg_score,
        "direction": direction,
        "unanimous": unanimous,
        "agree_pairs": agree_count,
        "disagree_pairs": disagree_count,
        "agreement_ratio": round(agree_count / (agree_count + disagree_count), 2) if (agree_count + disagree_count) > 0 else 0,
        "pair_detail": pairs,
    }

if __name__ == "__main__":
    print(f"=== Cross-Tool Correlation Snapshot ({datetime.now().strftime('%Y-%m-%d %H:%M ET')}) ===\n")
    snap = collect_snapshot()
    print("Layer Scores:")
    for k, v in snap.items():
        status = f"{v:+.3f}" if v is not None else "OFFLINE"
        print(f"  {k:20s} {status}")

    print()
    analysis = analyze_agreement(snap)
    if "error" in analysis:
        print(f"⚠️  {analysis['error']}")
    else:
        print(f"Direction: {analysis['direction']} (avg: {analysis['avg_score']:+.4f})")
        print(f"Unanimous: {'YES ✅' if analysis['unanimous'] else 'NO ⚠️'}")
        print(f"Agreement: {analysis['agree_pairs']}/{analysis['agree_pairs']+analysis['disagree_pairs']} pairs ({analysis['agreement_ratio']:.0%})")
        print("\nPairwise Detail:")
        for pair, info in analysis['pair_detail'].items():
            tag = "✅ AGREE" if info['agree'] else "❌ DISAGREE"
            print(f"  {pair:40s} {tag}  (strength: {info['strength']:+.4f})")

    # Output JSON for downstream consumption
    print(f"\n--- JSON ---")
    print(json.dumps(analysis, indent=2))
