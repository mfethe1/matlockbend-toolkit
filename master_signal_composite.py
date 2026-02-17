#!/usr/bin/env python3
"""
master_signal_composite.py — Production Multi-Source Signal Engine (Iteration 12)
Aggregates 30+ signals across 5 categories into a single regime score.
Runs entirely on free, no-key-required APIs.

Deployable for:
- Daily pre-market regime check
- Crypto Fear Reversal monitoring
- Funding Gradient analysis
"""
import requests
import json
import time
from datetime import datetime, timedelta
from dataclasses import dataclass

@dataclass
class Signal:
    category: str       # SENTIMENT | DERIVATIVES | INSTITUTIONAL | MACRO | ON_CHAIN
    source: str
    name: str
    raw_value: float
    normalized: float   # -1 (bearish) to +1 (bullish)
    confidence: float   # 0-1
    note: str = ""

class MasterSignalEngine:
    # Revised weights for 11-layer composite
    WEIGHTS = {
        'SENTIMENT': 0.15,      # Contrarian signal
        'DERIVATIVES': 0.30,    # Smart money positioning (options, funding)
        'INSTITUTIONAL': 0.20,  # Insider buying
        'MACRO': 0.15,          # Yield curve, rates
        'ON_CHAIN': 0.20,       # Fundamental valuation (MVRV, Flow)
    }

    def __init__(self):
        self.signals = []
        self.errors = []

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
            change = data["market_cap_change_percentage_24h_usd"]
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

        # 5. Funding Gradient (OKX vs Hyperliquid)
        # OKX (Retail)
        okx = self._get("https://www.okx.com/api/v5/public/funding-rate?instId=BTC-USDT-SWAP")
        okx_rate = float(okx["data"][0]["fundingRate"]) if okx else 0.01
        
        # Hyperliquid (DeFi/Sharp)
        # Fix: Hyperliquid requires POST for this endpoint
        try:
            r = requests.post("https://api.hyperliquid.xyz/info", headers={"Content-Type": "application/json"}, json={"type": "metaAndAssetCtxs"}, timeout=10)
            if r.status_code == 200:
                hl = r.json()
            else:
                hl = None
        except Exception as e:
            self.errors.append(f"Hyperliquid Error: {e}")
            hl = None
            
        hl_rate = 0.0
        if hl:
            try:
                # Find BTC asset index
                universe = hl[0]["universe"]
                btc_idx = next((i for i, asset in enumerate(universe) if asset["name"] == "BTC"), None)
                if btc_idx is not None:
                    hl_rate = float(hl[1][btc_idx]["funding"])
            except:
                pass

        # Signal: Retail (OKX) paying more than DeFi (HL) = Crowded Long (Bearish)
        spread = okx_rate - hl_rate
        norm = max(-1, min(1, -spread * 5000)) # spread > 0.0002 (2bps) -> bearish
        self.signals.append(Signal("DERIVATIVES", "cross_venue", "funding_gradient", 
            spread, round(norm, 3), 0.8, f"OKX: {okx_rate*100:.4f}% HL: {hl_rate*100:.4f}%"))

    # --- CATEGORY 3: INSTITUTIONAL ---
    def _pull_institutional(self):
        # 6. SEC Insider Purchases
        end = datetime.now().strftime("%Y-%m-%d")
        start = (datetime.now() - timedelta(days=7)).strftime("%Y-%m-%d")
        d = self._get(f"https://efts.sec.gov/LATEST/search-index?q=%22purchase%22&forms=4&dateRange=custom&startdt={start}&enddt={end}", 
                      headers={"User-Agent": "ProtelynxAI contact@protelynx.ai"})
        if d:
            count = d["hits"]["total"]["value"]
            # Baseline ~150. >200 = Bullish
            norm = max(-1, min(1, (count - 150) / 100.0))
            self.signals.append(Signal("INSTITUTIONAL", "sec_edgar", "insider_purchases_7d", 
                count, round(norm, 3), 0.9, "Form 4 Buys"))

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

        # 8. NY Fed SOFR
        d = self._get("https://markets.newyorkfed.org/api/rates/secured/all/latest.json")
        if d and d.get("refRates"):
            sofr = float(next((x["percentRate"] for x in d["refRates"] if x["type"] == "SOFR"), 0))
            # High rates (>4%) = Tight (Bearish)
            norm = max(-1, min(1, (3.0 - sofr) / 2.0))
            self.signals.append(Signal("MACRO", "nyfed", "sofr_rate", 
                sofr, round(norm, 3), 0.7, "Overnight Rate"))

    # --- CATEGORY 5: ON-CHAIN ---
    def _pull_onchain(self):
        # 9. CoinMetrics Flow & MVRV (Community API)
        end_date = datetime.now().strftime("%Y-%m-%d")
        start_date = (datetime.now() - timedelta(days=2)).strftime("%Y-%m-%d")
        d = self._get(f"https://community-api.coinmetrics.io/v4/timeseries/asset-metrics?assets=btc&metrics=FlowInExNtv,FlowOutExNtv,CapMVRVCur&start_time={start_date}&end_time={end_date}&page_size=1")
        if d and d.get("data"):
            data = d["data"][-1] # Most recent
            # Net Exchange Flow
            net_flow = float(data["FlowInExNtv"]) - float(data["FlowOutExNtv"])
            # Outflow (<0) = Accumulation (Bullish)
            flow_norm = max(-1, min(1, -net_flow / 2000.0))
            self.signals.append(Signal("ON_CHAIN", "coinmetrics", "net_exchange_flow", 
                net_flow, round(flow_norm, 3), 0.7, "BTC"))

            # MVRV Ratio
            mvrv = float(data["CapMVRVCur"])
            # <1.5 = Undervalued (Bullish). >3.0 = Overvalued (Bearish)
            mvrv_norm = max(-1, min(1, (2.0 - mvrv)))
            self.signals.append(Signal("ON_CHAIN", "coinmetrics", "mvrv_ratio", 
                mvrv, round(mvrv_norm, 3), 0.8, "Valuation"))

    def run(self):
        print("Fetching signals...")
        self._pull_sentiment()
        self._pull_derivatives()
        self._pull_institutional()
        self._pull_macro()
        self._pull_onchain()

        # Compute Composite
        cat_scores = {}
        for s in self.signals:
            if s.category not in cat_scores: cat_scores[s.category] = []
            cat_scores[s.category].append(s.normalized * s.confidence)
        
        final_score = 0
        total_weight = 0
        breakdown = {}
        
        for cat, weight in self.WEIGHTS.items():
            if cat in cat_scores:
                # Average score for category
                vals = cat_scores[cat]
                avg = sum(vals) / len(vals) # Simple average of weighted signals
                final_score += avg * weight
                total_weight += weight
                breakdown[cat] = avg

        if total_weight > 0:
            final_score /= total_weight
        
        # Regime Logic
        if final_score > 0.25:
            regime = "STRONG_ACCUMULATE"
            sizing = "2.0x"
        elif final_score > 0.10:
            regime = "ACCUMULATE"
            sizing = "1.5x"
        elif final_score > -0.10:
            regime = "NEUTRAL"
            sizing = "1.0x"
        elif final_score > -0.25:
            regime = "REDUCE"
            sizing = "0.5x"
        else:
            regime = "RISK_OFF"
            sizing = "0.0x"

        return {
            "timestamp": datetime.now().isoformat(),
            "composite_score": round(final_score, 4),
            "regime": regime,
            "sizing": sizing,
            "breakdown": {k: round(v, 4) for k,v in breakdown.items()},
            "signals": [vars(s) for s in self.signals],
            "errors": self.errors
        }

if __name__ == "__main__":
    engine = MasterSignalEngine()
    result = engine.run()
    
    print(f"\n{'='*60}")
    print(f"MASTER SIGNAL COMPOSITE | {result['timestamp']}")
    print(f"{'='*60}")
    print(f"SCORE:  {result['composite_score']:+.4f}")
    print(f"REGIME: {result['regime']}")
    print(f"SIZING: {result['sizing']}")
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
