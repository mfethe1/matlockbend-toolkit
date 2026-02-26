#!/usr/bin/env python3
"""
Intraday Scanner — Zero-dependency live market scanner.
Combines: Polygon (price/volume), UnusualWhales (flow), Brave (news), memU (memory).
Outputs: Actionable trade setups with conviction scores.

Usage: python3 intraday_scanner.py [--tickers SPY,QQQ,NVDA] [--store]
"""

import json
import sys
import os
from datetime import datetime, timezone
from urllib.request import Request, urlopen
from urllib.error import HTTPError, URLError

# Config
POLYGON_KEY = "uOtZLv0MxT_iRLpgAfZznnGipU5zdinO"
UW_KEY = "86bbd090-a255-48dd-b70d-1dce74280e5a"
MEMU_URL = "https://api-production-86f5.up.railway.app/api/v1/memu"
MEMU_KEY = "hEoq1voGJeKwppu89MVKwQhGDVPlN9ej7eUKCMmbke8"
TODAY = datetime.now(timezone.utc).strftime("%Y-%m-%d")
NOW = datetime.now(timezone.utc).strftime("%H:%M UTC")


def api_call(url, headers=None, timeout=10):
    try:
        req = Request(url, headers=headers or {})
        with urlopen(req, timeout=timeout) as resp:
            return json.loads(resp.read())
    except Exception as e:
        return {"_error": str(e)}


def curl_api(url, headers_list=None, timeout=10):
    """Fallback using curl for SSL issues."""
    import subprocess
    cmd = ["curl", "-s", "-m", str(timeout)]
    for h in (headers_list or []):
        cmd.extend(["-H", h])
    cmd.append(url)
    try:
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout+2)
        return json.loads(result.stdout)
    except:
        return {"_error": "curl failed"}


def get_intraday(ticker, minutes=5, bars=48):
    """Get intraday bars from Polygon."""
    data = api_call(
        f"https://api.polygon.io/v2/aggs/ticker/{ticker}/range/{minutes}/minute/{TODAY}/{TODAY}"
        f"?apiKey={POLYGON_KEY}&sort=desc&limit={bars}"
    )
    return data.get("results", [])


def get_prev_close(ticker):
    """Get previous close from Polygon."""
    data = api_call(f"https://api.polygon.io/v2/aggs/ticker/{ticker}/prev?apiKey={POLYGON_KEY}")
    results = data.get("results", [])
    return results[0] if results else {}


def get_flow_alerts():
    """Get flow from UnusualWhales via curl (avoids Python SSL issues)."""
    return curl_api(
        "https://api.unusualwhales.com/api/option-trades/flow-alerts",
        headers_list=[f"Authorization: Bearer {UW_KEY}"]
    )


def analyze_price_action(bars):
    """Simple technical analysis from price bars."""
    if len(bars) < 2:
        return {"trend": "INSUFFICIENT_DATA", "momentum_pct": 0, "latest": 0, "high": 0, "low": 0, "range_position": 0.5, "vol_ratio": 1.0, "breakout": None}
    
    # Bars are newest-first
    recent = bars[:6]   # Last 30 min
    prior = bars[6:12]  # Prior 30 min
    
    recent_avg = sum(b["c"] for b in recent) / len(recent)
    prior_avg = sum(b["c"] for b in prior) / len(prior) if prior else recent_avg
    
    latest = bars[0]["c"]
    high_of_day = max(b["h"] for b in bars)
    low_of_day = min(b["l"] for b in bars)
    day_range = high_of_day - low_of_day
    
    # Position in day range (0 = at low, 1 = at high)
    range_position = (latest - low_of_day) / day_range if day_range > 0 else 0.5
    
    # Trend: compare recent vs prior averages
    momentum = (recent_avg - prior_avg) / prior_avg * 100 if prior_avg else 0
    
    # Volume trend
    recent_vol = sum(b["v"] for b in recent)
    prior_vol = sum(b["v"] for b in prior) if prior else recent_vol
    vol_ratio = recent_vol / prior_vol if prior_vol > 0 else 1.0
    
    if momentum > 0.15:
        trend = "BULLISH"
    elif momentum < -0.15:
        trend = "BEARISH"
    else:
        trend = "NEUTRAL"
    
    # Breakout detection
    breakout = None
    if range_position > 0.95 and vol_ratio > 1.3:
        breakout = "BREAKOUT_HIGH"
    elif range_position < 0.05 and vol_ratio > 1.3:
        breakout = "BREAKDOWN_LOW"
    
    return {
        "trend": trend,
        "momentum_pct": round(momentum, 3),
        "latest": latest,
        "high": high_of_day,
        "low": low_of_day,
        "range_position": round(range_position, 2),
        "vol_ratio": round(vol_ratio, 2),
        "breakout": breakout,
    }


def score_setup(ticker, price_analysis, flow_data, prev_close):
    """Score a trade setup 0-100 based on confluence."""
    score = 50  # Base
    signals = []
    
    pa = price_analysis
    
    # Trend alignment
    if pa["trend"] == "BULLISH":
        score += 10
        signals.append("Bullish momentum")
    elif pa["trend"] == "BEARISH":
        score -= 10
        signals.append("Bearish momentum")
    
    # Volume confirmation
    if pa.get("vol_ratio", 1.0) > 1.5:
        score += 10
        signals.append(f"Volume surge ({pa['vol_ratio']}x)")
    elif pa.get("vol_ratio", 1.0) < 0.5:
        score -= 5
        signals.append("Low volume")
    
    # Breakout
    if pa.get("breakout") == "BREAKOUT_HIGH":
        score += 15
        signals.append("Breaking day high on volume")
    elif pa.get("breakout") == "BREAKDOWN_LOW":
        score -= 15
        signals.append("Breaking day low on volume")
    
    # Range position (mean reversion vs momentum)
    if 0.3 < pa.get("range_position", 0.5) < 0.7:
        score += 5
        signals.append("Mid-range (room to move)")
    
    # Flow confluence
    ticker_flow = [f for f in flow_data if f.get("ticker") == ticker]
    bullish_flow = sum(float(f.get("total_premium", 0)) for f in ticker_flow if f.get("type", "").lower() == "call")
    bearish_flow = sum(float(f.get("total_premium", 0)) for f in ticker_flow if f.get("type", "").lower() == "put")
    
    if bullish_flow > 200000:
        score += 10
        signals.append(f"Bullish flow ${bullish_flow:,.0f}")
    if bearish_flow > 200000:
        score -= 10
        signals.append(f"Bearish flow ${bearish_flow:,.0f}")
    
    # Sweeps = urgency
    sweeps = [f for f in ticker_flow if f.get("has_sweep")]
    if sweeps:
        score += 5
        signals.append(f"{len(sweeps)} sweep(s) detected")
    
    # Day change context
    if prev_close.get("c"):
        day_chg = (pa.get("latest", prev_close["c"]) - prev_close["c"]) / prev_close["c"] * 100
        if abs(day_chg) > 2:
            signals.append(f"Big day move ({day_chg:+.1f}%)")
    
    score = max(0, min(100, score))
    
    # Strategy suggestion
    if score >= 70 and pa["trend"] == "BULLISH":
        strategy = "BULL_CALL_SPREAD or CALL_DEBIT"
    elif score <= 30 and pa["trend"] == "BEARISH":
        strategy = "BEAR_PUT_SPREAD or PUT_DEBIT"
    elif 40 <= score <= 60:
        strategy = "IRON_CONDOR or BUTTERFLY (neutral)"
    else:
        strategy = "VERTICAL_SPREAD (direction TBD)"
    
    return {
        "score": score,
        "signals": signals,
        "strategy": strategy,
        "flow_bullish": bullish_flow,
        "flow_bearish": bearish_flow,
    }


def build_trade_plan(ticker, pa, setup):
    """Return pass/fail plan row for A+ table."""
    # ORB proxy: breakout signal + momentum
    orb_ok = pa.get("breakout") in ("BREAKOUT_HIGH", "BREAKDOWN_LOW") or abs(pa.get("momentum_pct", 0)) >= 0.15
    flow_delta = setup.get("flow_bullish", 0) - setup.get("flow_bearish", 0)
    flow_ok = abs(flow_delta) >= 150000
    gamma_bias = "CALL" if flow_delta > 0 else "PUT" if flow_delta < 0 else "NEUTRAL"

    # Rough expected-move breach proxy using range position extremes
    range_pos = pa.get("range_position", 0.5)
    em_breach_risk = "HIGH" if range_pos > 0.9 or range_pos < 0.1 else "MED" if range_pos > 0.8 or range_pos < 0.2 else "LOW"

    pass_gate = orb_ok and flow_ok and setup.get("score", 0) >= 60

    # Generic TP/SL rails
    if "IRON_CONDOR" in setup.get("strategy", ""):
        tp = "TP +25% max gain"
        sl = "SL -100% credit or noon cutoff"
    else:
        tp = "TP +30-40% on spread"
        sl = "SL -50% spread debit"

    return {
        "ticker": ticker,
        "score": setup.get("score", 0),
        "orb": "YES" if orb_ok else "NO",
        "em_risk": em_breach_risk,
        "gamma": gamma_bias,
        "flow": f"${flow_delta:,.0f}",
        "tp": tp,
        "sl": sl,
        "status": "PASS" if pass_gate else "HOLD",
    }


def store_memu(key, content, metadata):
    """Store to memU."""
    try:
        body = json.dumps({
            "agent_id": "macklemore",
            "namespace": "trading",
            "key": key,
            "content": content,
            "metadata": metadata,
        }).encode()
        req = Request(
            f"{MEMU_URL}/memories",
            data=body,
            headers={"X-API-Key": MEMU_KEY, "Content-Type": "application/json"},
            method="PUT"
        )
        with urlopen(req, timeout=10) as resp:
            return json.loads(resp.read())
    except Exception as e:
        return {"_error": str(e)}


def main():
    tickers = sys.argv[1].split(",") if len(sys.argv) > 1 else ["SPY", "QQQ", "NVDA", "AAPL", "TSLA"]
    store = "--store" in sys.argv
    
    print(f"\n{'='*60}")
    print(f"  🔍 INTRADAY SCANNER — {TODAY} {NOW}")
    print(f"  Tickers: {', '.join(tickers)}")
    print(f"{'='*60}")
    
    # Get flow data
    print("\n📡 Fetching flow alerts...")
    flow_raw = get_flow_alerts()
    flow_data = flow_raw.get("data", [])
    print(f"  Got {len(flow_data)} flow alerts")
    
    setups = []
    plan_rows = []
    
    for ticker in tickers:
        print(f"\n{'─'*40}")
        print(f"  📊 {ticker}")
        print(f"{'─'*40}")
        
        # Get data
        prev = get_prev_close(ticker)
        bars = get_intraday(ticker)
        
        if not prev.get("c"):
            print(f"  ⚠️  No price data for {ticker}")
            continue
        
        # Analyze
        pa = analyze_price_action(bars)
        setup = score_setup(ticker, pa, flow_data, prev)
        
        # Display
        day_chg = ((pa.get("latest", prev["c"]) - prev["c"]) / prev["c"] * 100) if prev.get("c") else 0
        
        star = "⭐" if setup["score"] >= 70 else "🔶" if setup["score"] >= 50 else "⬜"
        print(f"  {star} Conviction: {setup['score']}/100")
        print(f"  Price: ${pa.get('latest', prev['c']):.2f} ({day_chg:+.2f}% today)")
        print(f"  Trend: {pa['trend']} | Momentum: {pa.get('momentum_pct', 0):+.3f}%")
        print(f"  Range: ${pa.get('low', prev.get('l', '?')):.2f} - ${pa.get('high', prev.get('h', '?')):.2f} (Position: {pa.get('range_position', '?')})")
        print(f"  Volume Ratio: {pa.get('vol_ratio', 'N/A')}x")
        if pa.get("breakout"):
            print(f"  🚨 {pa['breakout']}")
        print(f"  Flow: Calls ${setup['flow_bullish']:,.0f} | Puts ${setup['flow_bearish']:,.0f}")
        print(f"  Strategy: {setup['strategy']}")
        print(f"  Signals: {', '.join(setup['signals'])}")
        
        setups.append({"ticker": ticker, **setup, "price": pa.get("latest", prev.get("c")), "trend": pa["trend"]})
        plan_rows.append(build_trade_plan(ticker, pa, setup))
    
    # Summary
    print(f"\n{'='*60}")
    print(f"  🏆 TOP SETUPS (by conviction)")
    print(f"{'='*60}")
    setups.sort(key=lambda x: x["score"], reverse=True)
    for s in setups[:5]:
        star = "⭐" if s["score"] >= 70 else "🔶" if s["score"] >= 50 else "⬜"
        print(f"  {star} {s['ticker']:6s} Score={s['score']:>3}/100 | {s['trend']:8s} | {s['strategy']}")
    
    print(f"\n{'='*60}")
    print("  🧭 A+ SETUP TABLE (PASS/FAIL)")
    print(f"{'='*60}")
    print("  Ticker | Score | ORB | EM-Risk | Gamma | FlowΔ | Status")
    print("  ------ | ----- | --- | ------- | ----- | ------ | ------")
    for r in sorted(plan_rows, key=lambda x: x["score"], reverse=True):
        print(f"  {r['ticker']:6s} | {r['score']:>5} | {r['orb']:>3} | {r['em_risk']:^7} | {r['gamma']:^5} | {r['flow']:>8} | {r['status']}")
        print(f"         TP: {r['tp']} | SL: {r['sl']}")

    # Store to memU
    if store and setups:
        print(f"\n💾 Storing to memU...")
        top = setups[0]
        content = f"Intraday scan {TODAY} {NOW}: Top setup {top['ticker']} score={top['score']}/100 ({top['trend']}). "
        content += f"Strategy: {top['strategy']}. "
        content += f"Signals: {', '.join(top['signals'][:3])}. "
        score_strs = [f"{s['ticker']}={s['score']}" for s in setups]
        content += f"All scores: {', '.join(score_strs)}"
        
        result = store_memu(
            f"scan-{TODAY}-{NOW.replace(':','')}",
            content,
            {"type": "signal", "date": TODAY, "time": NOW, "top_ticker": top["ticker"], "top_score": top["score"]}
        )
        if result.get("id"):
            print(f"  ✅ Stored (id:{result['id']})")
    
    print(f"\n✅ Scan complete. FOMC Minutes at 2PM ET — watch for volatility spike.\n")


if __name__ == "__main__":
    main()
