#!/usr/bin/env python3
"""
master_signal_composite.py — Production Multi-Source Signal Engine (Iteration 18)
Aggregates signals across 6 categories (incl. COT, Technicals, Insider) and selects a trading playbook.
Runs entirely on free, no-key-required APIs.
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
    from market_technicals import get_technicals
    from sec_insider import get_insider_sentiment
except ImportError as e:
    print(f"Warning: Core local modules not found ({e}). Running in degraded mode.")
    get_cot_zscore = None
    PlaybookRouter = None
    get_technicals = None
    get_insider_sentiment = None

try:
    from fng_signal import get_signal as get_fng_signal
except ImportError as e:
    print(f"Warning: fng_signal module not found ({e}). Falling back to direct alt.me call.")
    get_fng_signal = None

@dataclass
class Signal:
    category: str       # SENTIMENT | DERIVATIVES | INSTITUTIONAL | MACRO | ON_CHAIN | COT | TECHNICAL
    source: str
    name: str
    raw_value: float
    normalized: float   # -1 (bearish) to +1 (bullish)
    confidence: float   # 0-1
    note: str = ""

class MasterSignalEngine:
    # Weights for 13-layer composite (Iteration 18)
    WEIGHTS = {
        'SENTIMENT': 0.15,      # Contrarian signal
        'DERIVATIVES': 0.20,    # Smart money positioning (options, funding)
        'INSTITUTIONAL': 0.15,  # Insider buying
        'MACRO': 0.15,          # Yield curve, rates
        'ON_CHAIN': 0.10,       # Fundamental valuation (MVRV, Flow)
        'COT': 0.10,            # Weekly positioning extremes
        'TECHNICAL': 0.15       # Trend/Momentum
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
        # 1. Crypto Fear & Greed (module-first, fallback to direct API)
        if get_fng_signal:
            try:
                sig = get_fng_signal()
                if sig.get("status") == "ok":
                    self.signals.append(Signal(
                        "SENTIMENT",
                        "alt.me/fng_signal",
                        "crypto_fear_greed",
                        float(sig.get("raw_value", 50)),
                        float(sig.get("score", 0.0)),  # already contrarian-normalized
                        0.9,
                        f"{sig.get('classification', 'unknown')} | normalized_fng={sig.get('normalized_fng', 0)}"
                    ))
                else:
                    self.errors.append("fng_signal returned non-ok status; using fallback alt.me call")
            except Exception as e:
                self.errors.append(f"fng_signal module failed: {e}")

        if not any(s.name == "crypto_fear_greed" for s in self.signals):
            d = self._get("https://api.alternative.me/fng/?limit=7")
            if d and d.get("data"):
                val = int(d["data"][0]["value"])
                week_avg = sum(int(x["value"]) for x in d["data"]) / len(d["data"])
                # contrarian: low fear = bullish, high greed = bearish
                norm = (50 - val) / 50.0
                self.signals.append(Signal("SENTIMENT", "alt.me", "crypto_fear_greed",
                    val, round(norm, 3), 0.8, f"Week Avg: {week_avg:.0f} | fallback"))

        # 2. CoinGecko Momentum
        d = self._get("https://api.coingecko.com/api/v3/global")
        if d:
            data = d["data"]
            change = data.get("market_cap_change_percentage_24h_usd", 0)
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
            norm = max(-1, min(1, (pc_ratio - 0.7) * 3.0))
            self.signals.append(Signal("DERIVATIVES", "deribit", "pc_ratio", 
                pc_ratio, round(norm, 3), 0.8, f"Calls: {calls:.0f} Puts: {puts:.0f}"))

    # --- CATEGORY 3: INSTITUTIONAL ---
    def _pull_institutional(self):
        # 6. Insider Sentiment (Finnhub preferred; OpenInsider fallback)
        token = os.getenv('FINNHUB_API_KEY')
        if token:
            try:
                d = self._get(f"https://finnhub.io/api/v1/stock/insider-transactions?symbol=AAPL&token={token}")
                rows = d.get('data', []) if isinstance(d, dict) else []
                if rows:
                    buys = sum(1 for x in rows if float(x.get('change', 0) or 0) > 0)
                    sells = sum(1 for x in rows if float(x.get('change', 0) or 0) < 0)
                    total = buys + sells
                    if total > 0:
                        ratio = buys / total
                        norm = max(-1, min(1, (ratio - 0.55) / 0.45))
                        self.signals.append(Signal("INSTITUTIONAL", "finnhub", "insider_ratio", 
                            ratio, round(norm, 3), 0.85, f"AAPL buys={buys}, sells={sells}"))
                        return
            except Exception as e:
                self.errors.append(f"Finnhub insider call failed: {e}")

        if get_insider_sentiment:
            score, buys, sells, note = get_insider_sentiment()
            denom = max(1, buys + sells)
            self.signals.append(Signal("INSTITUTIONAL", "openinsider", "insider_ratio", 
                buys/denom, score, 0.75, note + f" | fallback"))
        else:
            self.errors.append("SEC module missing")

    # --- CATEGORY 4: MACRO ---
    def _pull_macro(self):
        # 7. Treasury Yield Curve
        d = self._get("https://api.fiscaldata.treasury.gov/services/api/fiscal_service/v2/accounting/od/avg_interest_rates?sort=-record_date&page[size]=5")
        if d and d["data"]:
            rates = {x["security_desc"]: float(x["avg_interest_rate_amt"]) for x in d["data"]}
            bills = rates.get("Treasury Bills", 0)
            notes = rates.get("Treasury Notes", 0)
            spread = notes - bills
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

    # --- CATEGORY 6: COT ---
    def _pull_cot(self):
        if not get_cot_zscore: return
        
        assets = [("BITCOIN", "BTC"), ("NASDAQ-100 CONSOLIDATED", "NDX")]
        for market, ticker in assets:
            res = get_cot_zscore(commodity=market)
            if "error" not in res:
                z = res["z_score_6mo"]
                if z <= -1.5: norm = 1.0; note = "Extreme Short (Bullish)"
                elif z >= 1.5: norm = -1.0; note = "Extreme Long (Bearish)"
                else: norm = 0.0; note = "Neutral"
                
                self.signals.append(Signal("COT", "cftc_socrata", f"cot_{ticker.lower()}", 
                    z, norm, 0.9, note))
            else:
                pass # self.errors.append(f"COT Error {market}: {res['error']}")

    # --- CATEGORY 7: TECHNICAL ---
    def _pull_technical(self):
        if not get_technicals: return
        
        # Pull BTC Technicals
        res = get_technicals("BTC")
        if "error" not in res:
            self.signals.append(Signal("TECHNICAL", "stooq", "tech_btc", 
                res["price"], res["score"], 0.8, f"RSI:{res['rsi']:.1f} {res['note']}"))
        else:
            self.errors.append(f"Tech Error BTC: {res['error']}")

        # Pull SPX Technicals (for context)
        res_spx = get_technicals("SPX")
        if "error" not in res_spx:
            self.signals.append(Signal("TECHNICAL", "stooq", "tech_spx", 
                res_spx["price"], res_spx["score"], 0.6, f"RSI:{res_spx['rsi']:.1f}"))

    def run(self):
        print("Fetching signals...")
        self._pull_sentiment()
        self._pull_derivatives()
        self._pull_institutional()
        self._pull_macro()
        self._pull_onchain()
        self._pull_cot()
        self._pull_technical()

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
            cot_z = next((s.raw_value for s in self.signals if s.name == "cot_btc"), None)
            tech_score = next((s.normalized for s in self.signals if s.name == "tech_btc"), 0)
            
            snap = Snapshot(
                symbol="BTC",
                technical_score=tech_score,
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
