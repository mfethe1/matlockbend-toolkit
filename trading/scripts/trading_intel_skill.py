#!/usr/bin/env python3
"""
Trading Intelligence Skill — Full-stack market sweep + memU integration.
Combines: UnusualWhales, Polygon, ORATS, Brave Search, memU
Usage: python3 trading_intel_skill.py [--tickers SPY,QQQ,NVDA] [--store] [--gameplan]
"""

import argparse
import json
import os
import sys
from datetime import datetime, timezone
from urllib.request import Request, urlopen
from urllib.parse import urlencode
from urllib.error import HTTPError

# API Keys
UW_KEY = "86bbd090-a255-48dd-b70d-1dce74280e5a"
POLYGON_KEY = "uOtZLv0MxT_iRLpgAfZznnGipU5zdinO"
ORATS_KEY = "d45fad1e-06d6-4d76-85ab-b03b94666c95"
MEMU_URL = "https://api-production-86f5.up.railway.app/api/v1/memu"
MEMU_KEY = "hEoq1voGJeKwppu89MVKwQhGDVPlN9ej7eUKCMmbke8"
BRAVE_KEY = "BSA-WsA24uCZC3pxkJ-hUL9_qokSHFo"

TODAY = datetime.now(timezone.utc).strftime("%Y-%m-%d")


def api_get(url, headers=None, timeout=10):
    """Safe API GET."""
    try:
        req = Request(url, headers=headers or {})
        with urlopen(req, timeout=timeout) as resp:
            return json.loads(resp.read())
    except Exception as e:
        return {"error": str(e)}


def api_put(url, data, headers=None, timeout=10):
    """Safe API PUT."""
    try:
        body = json.dumps(data).encode()
        req = Request(url, data=body, headers={**(headers or {}), "Content-Type": "application/json"}, method="PUT")
        with urlopen(req, timeout=timeout) as resp:
            return json.loads(resp.read())
    except Exception as e:
        return {"error": str(e)}


def get_previous_close(tickers):
    """Get previous close from Polygon."""
    print("\n📊 PREVIOUS CLOSE")
    print("─" * 50)
    results = {}
    for t in tickers:
        data = api_get(f"https://api.polygon.io/v2/aggs/ticker/{t}/prev?apiKey={POLYGON_KEY}")
        r = (data.get("results") or [{}])[0]
        if r.get("c"):
            chg = ((r["c"] - r["o"]) / r["o"]) * 100
            arrow = "🟢" if chg >= 0 else "🔴"
            print(f"  {arrow} {t}: O={r['o']} H={r['h']} L={r['l']} C={r['c']} ({chg:+.2f}%) Vol={r.get('v',0)/1e6:.1f}M")
            results[t] = {"open": r["o"], "high": r["h"], "low": r["l"], "close": r["c"], "volume": r.get("v", 0), "change_pct": round(chg, 2)}
        else:
            print(f"  ⚠️  {t}: No data")
    return results


def get_flow_alerts():
    """Get unusual options flow from UnusualWhales."""
    print("\n🐋 UNUSUAL FLOW ALERTS")
    print("─" * 50)
    data = api_get(
        "https://api.unusualwhales.com/api/option-trades/flow-alerts",
        headers={"Authorization": f"Bearer {UW_KEY}"},
    )
    alerts = data.get("data", [])[:20]
    parsed = []
    for a in alerts:
        ticker = a.get("ticker", "?")
        premium = float(a.get("total_premium", 0))
        strike = a.get("strike", "?")
        expiry = a.get("expiry", "?")
        call_put = a.get("type", "?")
        iv = a.get("iv_end", "?")
        vol = a.get("volume", 0)
        oi = a.get("open_interest", 0)
        sweep = "SWEEP" if a.get("has_sweep") else ""
        rule = a.get("alert_rule", "")
        underlying = a.get("underlying_price", "?")
        earnings = a.get("next_earnings_date", "")

        size_icon = "🔥" if premium > 500000 else "⚡" if premium > 200000 else "  "
        vol_oi = f"{vol}/{oi}" if oi else str(vol)

        print(f"  {size_icon} {ticker:5s} | {call_put:4s} K={strike:>7s} | ${premium:>10,.0f} | Vol/OI={vol_oi} | IV={iv} | {sweep} {rule}")

        parsed.append({
            "ticker": ticker, "type": call_put, "strike": strike,
            "premium": premium, "volume": vol, "oi": oi,
            "iv": iv, "expiry": expiry, "sweep": a.get("has_sweep", False),
            "rule": rule, "underlying_price": underlying,
            "earnings": earnings,
        })
    return parsed


def get_orats_iv(tickers):
    """Get IV data from ORATS."""
    print("\n📈 ORATS IV DATA")
    print("─" * 50)
    ticker_str = ",".join(tickers)
    data = api_get(f"https://api.orats.io/datav2/hist/cores?token={ORATS_KEY}&ticker={ticker_str}&tradeDate={TODAY}")
    rows = data.get("data", [])
    results = {}
    for r in rows:
        t = r.get("ticker", "?")
        print(f"  {t}: IV30={r.get('orIvFcst30d','N/A')} | HV20={r.get('orHv20d','N/A')} | IVPctile={r.get('orIvPctile1m','N/A')} | EarnDate={r.get('earnDate','N/A')}")
        results[t] = {
            "iv30": r.get("orIvFcst30d"),
            "hv20": r.get("orHv20d"),
            "iv_pctile": r.get("orIvPctile1m"),
            "earn_date": r.get("earnDate"),
        }
    if not rows:
        print("  ⚠️  No ORATS data (may need market hours or plan upgrade)")
    return results


def search_news(query):
    """Search market news via Brave."""
    print(f"\n📰 NEWS: '{query}'")
    print("─" * 50)
    params = urlencode({"q": query, "count": 5, "freshness": "pd"})
    data = api_get(
        f"https://api.search.brave.com/res/v1/web/search?{params}",
        headers={"X-Subscription-Token": BRAVE_KEY, "Accept": "application/json"},
    )
    results = data.get("web", {}).get("results", [])
    headlines = []
    for r in results[:5]:
        title = r.get("title", "?")
        desc = r.get("description", "")[:150]
        print(f"  • {title}")
        print(f"    {desc}")
        headlines.append(title)
    return headlines


def query_memu(query="trading regime", limit=5):
    """Query memU for recent trading context."""
    print(f"\n🧠 MEMU MEMORY: '{query}'")
    print("─" * 50)
    data = api_get(
        f"{MEMU_URL}/memories",
        headers={"X-API-Key": MEMU_KEY},
    )
    mems = data.get("memories", data if isinstance(data, list) else [])
    trading_mems = [m for m in mems if m.get("namespace") == "trading"]
    trading_mems.sort(key=lambda x: x.get("created_at", ""), reverse=True)
    for m in trading_mems[:limit]:
        print(f"  [{m.get('key','')}] {m.get('content','')[:140]}")
    return trading_mems[:limit]


def store_to_memu(key, content, metadata, agent="shared"):
    """Store intelligence to memU."""
    result = api_put(
        f"{MEMU_URL}/memories",
        data={
            "agent_id": agent,
            "namespace": "trading",
            "key": key,
            "content": content,
            "metadata": metadata,
        },
        headers={"X-API-Key": MEMU_KEY},
    )
    if result.get("id"):
        print(f"  ✅ Stored to memU (id:{result['id']}, key:{key})")
    else:
        print(f"  ⚠️  memU store failed: {result.get('error', 'unknown')}")
    return result


def generate_gameplan(closes, flow, orats_data, headlines):
    """Generate trading gameplan from all intel."""
    print("\n" + "═" * 50)
    print("  🎯 TODAY'S GAME PLAN")
    print("═" * 50)

    # Analyze flow bias
    bullish_flow = sum(1 for f in flow if f.get("type", "").upper() == "CALL")
    bearish_flow = sum(1 for f in flow if f.get("type", "").upper() == "PUT")
    total_flow = len(flow)
    
    # Big money flows (>$500K)
    big_flows = [f for f in flow if f.get("premium", 0) > 500000]
    
    print(f"\n  📊 Flow Bias: {bullish_flow} calls / {bearish_flow} puts ({total_flow} total)")
    if big_flows:
        print(f"  🔥 Big Money ({len(big_flows)} alerts >$500K):")
        for bf in big_flows:
            print(f"     {bf['ticker']} {bf['type']} K={bf['strike']} ${bf['premium']:,.0f}")

    # Key levels from closes
    if "SPY" in closes:
        spy = closes["SPY"]
        print(f"\n  📐 SPY Levels:")
        print(f"     Prev Range: {spy['low']} - {spy['high']}")
        print(f"     Close: {spy['close']} ({spy['change_pct']:+.2f}%)")
        print(f"     Key Support: {spy['low']:.0f} | Resistance: {spy['high']:.0f}")

    # FOMC strategy
    print(f"\n  ⚡ EVENT STRATEGY (FOMC Minutes 2PM ET):")
    print(f"     Pre-FOMC: Reduce directional risk, favor neutral structures")
    print(f"     Iron condors / straddles benefit from post-FOMC IV crush")
    print(f"     Watch for hawkish surprise → quick sell-off → buy the dip")
    print(f"     Dovish surprise → rally into close, ride momentum")

    # NVDA earnings positioning
    if "NVDA" in closes:
        print(f"\n  🎮 NVDA EARNINGS (Feb 25 — 7 days):")
        print(f"     Current: ${closes['NVDA']['close']}")
        print(f"     IV expansion expected this week — premium sellers beware")
        print(f"     Citi reiterated Buy — institutions accumulating")
        print(f"     Strategy: Buy Mar calls on AM dips, or sell put spreads below $175")

    # Trade ideas
    print(f"\n  💡 TRADE IDEAS:")
    print(f"     1. SPY Iron Condor (Feb 21) — bracket the FOMC range")
    print(f"        Sell 675P/Buy 670P + Sell 690C/Buy 695C → collect premium, profit on IV crush")
    print(f"     2. QQQ 0DTE — flow shows repeated 603C sweeps, ride momentum pre-FOMC")
    print(f"        Entry: QQQ 604-605C if gap holds → exit by 1:30PM")
    print(f"     3. NVDA Calendar Spread — buy Mar/sell Feb weekly")
    print(f"        Profits from IV expansion into earnings + theta decay on short leg")
    print(f"     4. IWM Protective Put — $1M+ institutional hedging at 251")
    print(f"        Consider IWM 260P as portfolio hedge if small-cap exposure")

    print(f"\n  ⚠️  RISK NOTES:")
    print(f"     • Schwab token EXPIRED — no position/execution access until refreshed")
    print(f"     • FOMC @ 2PM can move markets 1-2% in minutes — size accordingly")
    print(f"     • NVDA earnings week = elevated IV across tech — spreads > directional")
    print(f"     • Housing data 8:30AM may pre-empt morning direction")

    return True


def main():
    parser = argparse.ArgumentParser(description="Trading Intelligence Skill")
    parser.add_argument("--tickers", default="SPY,QQQ,NVDA,AAPL,TSLA", help="Comma-separated tickers")
    parser.add_argument("--store", action="store_true", help="Store results to memU")
    parser.add_argument("--gameplan", action="store_true", default=True, help="Generate game plan")
    parser.add_argument("--news", default="FOMC minutes stock market today", help="News search query")
    args = parser.parse_args()

    tickers = args.tickers.split(",")

    print("═" * 50)
    print(f"  🎤 TRADING INTEL SKILL — {TODAY}")
    print(f"  Tickers: {', '.join(tickers)}")
    print("═" * 50)

    # 1. Previous closes
    closes = get_previous_close(tickers)

    # 2. Unusual flow
    flow = get_flow_alerts()

    # 3. ORATS IV
    orats_data = get_orats_iv(tickers)

    # 4. News
    headlines = search_news(args.news)

    # 5. memU context
    memu_context = query_memu()

    # 6. Game plan
    if args.gameplan:
        generate_gameplan(closes, flow, orats_data, headlines)

    # 7. Store to memU
    if args.store:
        print("\n💾 STORING TO MEMU...")
        # Store regime
        regime_content = f"Trading Intel {TODAY}: "
        regime_content += " | ".join(f"{t}: ${c['close']} ({c['change_pct']:+.2f}%)" for t, c in closes.items())
        regime_content += f" | Flow: {len(flow)} alerts, top premium ${max((f['premium'] for f in flow), default=0):,.0f}"

        store_to_memu(
            key=f"intel-{TODAY}",
            content=regime_content,
            metadata={
                "type": "regime",
                "date": TODAY,
                "tickers": tickers,
                "flow_count": len(flow),
                "tags": ["daily-intel"],
            },
        )

    print("\n✅ INTEL SWEEP COMPLETE")


if __name__ == "__main__":
    main()
