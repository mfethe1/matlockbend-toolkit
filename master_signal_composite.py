#!/usr/bin/env python3
"""
master_signal_composite.py — Production Multi-Source Signal Engine (Iteration 17)
Aggregates signals across 6 categories (incl. COT) and selects a trading playbook.
Runs entirely on free, no-key-required APIs (except optional FMP/EIA).
"""
import requests
import json
import time
import sys
import os
from datetime import datetime, timedelta
from dataclasses import dataclass

# Add workspace to path to import local modules
sys.path.append("/home/michael-fethe/.openclaw/workspace")
try:
    from cot_zscore import get_cot_zscore
    from playbook_router import PlaybookRouter, Snapshot
except ImportError as e:
    print(f"Warning: Local modules not found ({e}). Running in degraded mode.")
    get_cot_zscore = None
    PlaybookRouter = None

@dataclass
class Signal:
    category: str       # SENTIMENT | DERIVATIVES | INSTITUTIONAL | MACRO | ON_CHAIN | COT
    source: str
    name: str
    raw_value: float
    normalized: float   # -1 (bearish) to +1 (bullish)
    confidence: float   # 0-1
    note: str = ""

class MasterSignalEngine:
    # Weights for 7-layer composite (Iteration 17+)
    WEIGHTS = {
        'SENTIMENT': 0.14,      # Contrarian signal
        'DERIVATIVES': 0.24,    # Smart money positioning (options, funding)
        'INSTITUTIONAL': 0.14,  # Insider buying
        'MACRO': 0.14,          # Yield curve, rates
        'ON_CHAIN': 0.14,       # Fundamental valuation (MVRV, Flow)
        'COT': 0.14,            # Weekly positioning extremes
        'TECHNICAL': 0.16        # Price/structure trend filter
    }

    def __init__(self):
        self.signals = []
        self.errors = []
        self.scores = {k: 0.0 for k in self.WEIGHTS.keys()}

    def _get(self, url, **kwargs):
        try:
            r = requests.get(url, timeout=10, **kwargs)
            r.raise_for_status()
            return r.json()
        except Exception as e:
            self.errors.append(f"Error fetching {url}: {str(e)}")
            return None

    # --- CATEGORY 1: SENTIMENT ---
    def _pull_sentiment(self):
        # 1. Crypto Fear & Greed
        d = self._get("https://api.alternative.me/fng/?limit=7")
        if d:
            val = int(d["data"][0]["value"])
            week_avg = sum(int(x["value"]) for x in d["data"]) / len(d["data"])
            # Contrarian: Extreme Fear (<20) = Bullish
            norm = (50 - val) / 50.0 
            self.signals.append(Signal("SENTIMENT", "alt.me", "crypto_fear_greed", 
                val, round(norm, 3), 0.8, f"Week Avg: {week_avg:.0f}"))

        # 2. CoinGecko Momentum
        d = self._get("https://api.coingecko.com/api/v3/global")
        if d:
            data = d["data"]
            change = data.get("market_cap_change_percentage_24h_usd", 0)
            # Momentum: Rising = Bullish
            norm = max(-1, min(1, change / 5.0))
            self.signals.append(Signal("SENTIMENT", "coingecko", "market_momentum", 
                change, round(norm, 3), 0.6, "24h Mcap Change"))

    # --- CATEGORY 2: DERIVATIVES (Smart Money) ---
    def _pull_derivatives(self):
        # 3. Deribit DVOL (Volatility)
        now_ms = int(time.time() * 1000)
        d = self._get(f"https://www.deribit.com/api/v2/public/get_volatility_index_data?currency=BTC&resolution=3600&start_timestamp={now_ms - 86400000}&end_timestamp={now_ms}")
        if d and d.get("result", {}).get("data"):
            data = d["result"]["data"]
            curr = data[-1][4]
            prev = data[0][4]
            # Vol Crush: Declining vol = Bullish
            change = curr - prev
            norm = max(-1, min(1, -change / 5.0))
            self.signals.append(Signal("DERIVATIVES", "deribit", "btc_dvol", 
                curr, round(norm, 3), 0.7, f"24h Change: {change:+.2f}%"))

        # 4. Deribit Put/Call Ratio
        d = self._get("https://www.deribit.com/api/v2/public/get_book_summary_by_currency?currency=BTC&kind=option")
        if d:
            calls = sum(x["open_interest"] for x in d["result"] if "C" in x["instrument_name"])
            puts = sum(x["open_interest"] for x in d["result"] if "P" in x["instrument_name"])
            pc_ratio = puts / calls if calls > 0 else 1.0
            # Low P/C (<0.6) = Complacency (Bearish). High (>1.0) = Fear/Hedging (Bullish)
            norm = max(-1, min(1, (pc_ratio - 0.7) * 3.0))
            self.signals.append(Signal("DERIVATIVES", "deribit", "pc_ratio", 
                pc_ratio, round(norm, 3), 0.8, f"Calls: {calls:.0f} Puts: {puts:.0f}"))

    # --- CATEGORY 3: INSTITUTIONAL ---
    def _pull_institutional(self):
        # 6. SEC Insider Purchases via SEC search (fallback-safe)
        end = datetime.now().strftime("%Y-%m-%d")
        start = (datetime.now() - timedelta(days=7)).strftime("%Y-%m-%d")
        headers = {
            "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
        }

        # Primary query (insider language)
        queries = [
            f"q=\"purchase\"&forms=4&dateRange=custom&startdt={start}&enddt={end}",
            f"q=\"Form 4\"&forms=4&dateRange=custom&startdt={start}&enddt={end}",
            f"q=\"insider\"&forms=4&dateRange=custom&startdt={start}&enddt={end}",
        ]

        sec_count = None
        for q in queries:
            try:
                d = self._get(f"https://efts.sec.gov/LATEST/search-index?{q}", headers=headers)
                if d and isinstance(d, dict) and d.get("hits") and isinstance(d["hits"], dict):
                    sec_count = int(d["hits"]["total"]["value"])
                    break
            except Exception:
                continue

        if sec_count is None:
            self.errors.append("SEC EDGAR institutional data unavailable")
            return

        # Baseline around 150 for this window works reasonably in prior runs.
        # If count is 0/low it can reflect low-reporting days, so confidence is reduced.
        conf = 0.75 if sec_count > 25 else 0.55
        norm = max(-1, min(1, (sec_count - 150) / 100.0))

        self.signals.append(Signal("INSTITUTIONAL", "sec_edgar", "insider_purchases_7d",
            sec_count, round(norm, 3), conf, f"Form 4-like filings: {sec_count}"))

    # --- CATEGORY 4: MACRO ---
    def _pull_macro(self):
        # 7. Treasury Yield Curve
        d = self._get("https://api.fiscaldata.treasury.gov/services/api/fiscal_service/v2/accounting/od/avg_interest_rates?sort=-record_date&page[size]=5")
        if d and d["data"]:
            rates = {x["security_desc"]: float(x["avg_interest_rate_amt"]) for x in d["data"]}
            bills = rates.get("Treasury Bills", 0)
            notes = rates.get("Treasury Notes", 0)
            spread = notes - bills
            # Inverted (<0) = Recessionary (Bearish)
            norm = max(-1, min(1, spread * 2.0))
            self.signals.append(Signal("MACRO", "treasury", "yield_curve", 
                spread, round(norm, 3), 0.9, f"10Y-3M Spread"))

    # --- CATEGORY 5: ON-CHAIN ---
    def _pull_onchain(self):
        # 9. CoinMetrics Flow & MVRV
        end_date = datetime.now().strftime("%Y-%m-%d")
        start_date = (datetime.now() - timedelta(days=2)).strftime("%Y-%m-%d")
        d = self._get(f"https://community-api.coinmetrics.io/v4/timeseries/asset-metrics?assets=btc&metrics=FlowInExNtv,FlowOutExNtv,CapMVRVCur&start_time={start_date}&end_time={end_date}&page_size=1")
        if d and d.get("data"):
            data = d["data"][-1]
            net_flow = float(data["FlowInExNtv"]) - float(data["FlowOutExNtv"])
            flow_norm = max(-1, min(1, -net_flow / 2000.0))
            self.signals.append(Signal("ON_CHAIN", "coinmetrics", "net_exchange_flow", 
                net_flow, round(flow_norm, 3), 0.7, "BTC Outflow"))

            mvrv = float(data["CapMVRVCur"])
            mvrv_norm = max(-1, min(1, (2.0 - mvrv)))
            self.signals.append(Signal("ON_CHAIN", "coinmetrics", "mvrv_ratio", 
                mvrv, round(mvrv_norm, 3), 0.8, "Valuation"))

    # --- CATEGORY 6: TECHNICAL ---
    def _pull_technical(self):
        # 10. BTC price trend from CoinGecko market chart
        try:
            d = self._get("https://api.coingecko.com/api/v3/coins/bitcoin/market_chart?vs_currency=usd&days=30&interval=daily")
            if d and d.get("prices") and len(d["prices"]) >= 5:
                prices = [float(p[1]) for p in d["prices"] if isinstance(p, list) and len(p) >= 2]
                if len(prices) >= 6:
                    r1 = (prices[-1] - prices[-2]) / prices[-2]
                    r5 = (prices[-1] - prices[-6]) / prices[-6] if len(prices) >= 6 else 0
                    sma5 = sum(prices[-6:-1]) / 5
                    sma20 = sum(prices[-21:]) / min(21, len(prices)-1)
                    # Trend score from 1d + 5d + short/medium MA squeeze
                    norm = (0.5 * (r1 * 10)) + (0.3 * (r5 * 5)) + (0.2 * ((prices[-1] / sma5) - 1 if sma5 else 0))
                    norm = max(-1, min(1, norm))
                    self.signals.append(Signal("TECHNICAL", "coingecko", "btc_trend",
                        prices[-1], round(norm, 3), 0.8,
                        f"r1d={r1:+.2%}, r5d={r5:+.2%}, sma5_dev={(prices[-1]-sma5)/sma5:+.2%}"))
            else:
                self.errors.append("CoinGecko market_chart insufficient data")
        except Exception as e:
            self.errors.append(f"Technical fetch failed: {e}")

    # --- CATEGORY 7: COT (Commitment of Traders) ---
    def _pull_cot(self):
        if not get_cot_zscore:
            return
        
        # We check BTC (CME) and Gold (cross-check commodity proxy)
        assets = [("BITCOIN", "BTC"), ("GOLD", "GOLD")]
        
        for market, ticker in assets:
            res = get_cot_zscore(commodity=market)
            if "error" not in res:
                z = res["z_score_6mo"]
                # Mean reversion logic:
                # Extreme Short (z < -1.5) -> Bullish (+1.0)
                # Extreme Long (z > 1.5) -> Bearish (-1.0)
                # Neutral -> 0.0
                
                if z <= -1.5:
                    norm = 1.0
                    note = "Extreme Short (Bullish)"
                elif z >= 1.5:
                    norm = -1.0
                    note = "Extreme Long (Bearish)"
                else:
                    norm = 0.0
                    note = "Neutral"
                
                self.signals.append(Signal("COT", "cftc_socrata", f"cot_{ticker.lower()}", 
                    z, norm, 0.9, note))
            else:
                self.errors.append(f"COT Error {market}: {res['error']}")

    def run(self):
        print("Fetching signals...")
        self._pull_sentiment()
        self._pull_derivatives()
        self._pull_institutional()
        self._pull_macro()
        self._pull_onchain()
        self._pull_technical()
        self._pull_cot()

        # Compute Composite
        cat_scores = {}
        for s in self.signals:
            if s.category not in cat_scores: cat_scores[s.category] = []
            cat_scores[s.category].append(s.normalized * s.confidence)
        
        final_score = 0
        total_weight = 0
        
        for cat, weight in self.WEIGHTS.items():
            if cat in cat_scores and cat_scores[cat]:
                vals = cat_scores[cat]
                avg = sum(vals) / len(vals)
                final_score += avg * weight
                total_weight += weight
                self.scores[cat] = avg # Store for router

        if total_weight > 0:
            final_score /= total_weight
        
        # Playbook Selection (Router)
        playbook = "N/A"
        size_mult = 0.0
        reason = "Router inactive"
        
        if PlaybookRouter:
            # Map signals to snapshot
            # Find COT z-score for BTC
            cot_z = next((s.raw_value for s in self.signals if s.name == "cot_btc"), None)
            
            snap = Snapshot(
                symbol="BTC",
                technical_score=self.scores.get("TECHNICAL", 0),
                flow_score=self.scores.get("DERIVATIVES", 0),
                sentiment_score=self.scores.get("SENTIMENT", 0),
                macro_score=self.scores.get("MACRO", 0),
                cot_z_score=cot_z,
                iv_rank=50.0 # Placeholder
            )
            pb_res = PlaybookRouter.select_playbook(snap)
            playbook = pb_res["playbook"]
            size_mult = pb_res["size_mult"]
            reason = pb_res["reason"]

        return {
            "timestamp": datetime.now().isoformat(),
            "composite_score": round(final_score, 4),
            "playbook": playbook,
            "size_mult": size_mult,
            "reason": reason,
            "breakdown": {k: round(v, 4) for k,v in self.scores.items()},
            "signals": [vars(s) for s in self.signals],
            "errors": self.errors
        }

if __name__ == "__main__":
    engine = MasterSignalEngine()
    result = engine.run()
    
    print(f"\n{'='*60}")
    print(f"MASTER SIGNAL COMPOSITE | {result['timestamp']}")
    print(f"{'='*60}")
    print(f"SCORE:    {result['composite_score']:+.4f}")
    print(f"PLAYBOOK: {result['playbook']} ({result['size_mult']}x)")
    print(f"REASON:   {result['reason']}")
    print(f"{'-'*60}")
    print("CATEGORY BREAKDOWN:")
    for cat, score in result['breakdown'].items():
        print(f"  {cat:<15} : {score:+.4f}")
    print(f"{'-'*60}")
    print("SIGNALS:")
    for s in result['signals']:
        print(f"  [{s['category'][:4]}] {s['name']:<20} : {s['normalized']:+.2f} ({s['raw_value']}) {s['note']}")
    
    if result['errors']:
        print(f"\nERRORS: {result['errors']}")
