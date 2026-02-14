#!/usr/bin/env python3
"""
signal_stacker_v2.py — Enhanced Multi-Source Signal Stacker
Iteration 6: Adds OKX derivatives data (L/S ratio, taker flow, margin, funding),
Deribit put/call ratio + DVOL, mempool on-chain data.

18 free endpoints, zero API keys required.
"""
import requests
import json
from datetime import datetime, timedelta
from dataclasses import dataclass, field
from typing import Optional

@dataclass
class Signal:
    category: str       # SENTIMENT | DERIVATIVES | INSTITUTIONAL | MACRO | ON_CHAIN
    source: str
    name: str
    raw_value: float
    normalized: float   # -1 (bearish) to +1 (bullish)
    confidence: float   # 0-1
    note: str = ""

class SignalStackerV2:
    WEIGHTS = {
        'SENTIMENT': 0.15,
        'DERIVATIVES': 0.30,    # Upgraded — we now have 6+ derivative signals
        'INSTITUTIONAL': 0.25,
        'MACRO': 0.15,
        'ON_CHAIN': 0.15,
    }

    def __init__(self):
        self.signals: list[Signal] = []
        self.errors: list[str] = []

    def _get(self, url, **kwargs):
        try:
            r = requests.get(url, timeout=8, **kwargs)
            r.raise_for_status()
            return r.json()
        except Exception as e:
            self.errors.append(f"{url}: {e}")
            return None

    def pull_all(self):
        self._pull_crypto_fg()
        self._pull_okx_funding()
        self._pull_okx_ls_ratio()
        self._pull_okx_taker_volume()
        self._pull_okx_margin()
        self._pull_deribit_pc_ratio()
        self._pull_deribit_dvol()
        self._pull_sec_insider()
        self._pull_treasury()
        self._pull_coingecko()
        self._pull_defi_tvl()
        self._pull_mempool()
        self._pull_btc_hashrate()

    def _pull_crypto_fg(self):
        d = self._get("https://api.alternative.me/fng/?limit=7")
        if not d: return
        val = int(d["data"][0]["value"])
        week = [int(x["value"]) for x in d["data"]]
        avg_week = sum(week) / len(week)
        # Contrarian: extreme fear = bullish
        norm = (50 - val) / 50
        self.signals.append(Signal("SENTIMENT", "alt.me", "crypto_fear_greed",
            val, round(norm, 3), 0.7, f"Week avg: {avg_week:.0f}"))

    def _pull_okx_funding(self):
        d = self._get("https://www.okx.com/api/v5/public/funding-rate?instId=BTC-USDT-SWAP")
        if not d or not d.get("data"): return
        rate = float(d["data"][0]["fundingRate"])
        # Negative = shorts paying = contrarian bullish. Positive = longs paying = neutral/bearish
        norm = max(-1, min(1, -rate * 5000))
        self.signals.append(Signal("DERIVATIVES", "okx", "btc_funding_rate",
            rate, round(norm, 3), 0.8, f"{'Shorts' if rate < 0 else 'Longs'} paying"))

    def _pull_okx_ls_ratio(self):
        d = self._get("https://www.okx.com/api/v5/rubik/stat/contracts/long-short-account-ratio?ccy=BTC&period=1D")
        if not d or not d.get("data"): return
        ratio = float(d["data"][0][1])
        prev = float(d["data"][1][1]) if len(d["data"]) > 1 else ratio
        # ratio > 1 = more longs. Contrarian: extreme longs = bearish, extreme shorts = bullish
        # 1.75 is slightly long-heavy. Neutral at ~1.5
        norm = max(-1, min(1, (1.5 - ratio) * 2))
        trend = "declining" if ratio < prev else "rising"
        self.signals.append(Signal("DERIVATIVES", "okx", "btc_long_short_ratio",
            ratio, round(norm, 3), 0.7, f"L/S={ratio:.2f} ({trend} from {prev:.2f})"))

    def _pull_okx_taker_volume(self):
        d = self._get("https://www.okx.com/api/v5/rubik/stat/taker-volume?ccy=BTC&instType=CONTRACTS&period=1H")
        if not d or not d.get("data"): return
        latest = d["data"][0]
        buy, sell = float(latest[1]), float(latest[2])
        total = buy + sell
        buy_pct = buy / total if total > 0 else 0.5
        # >0.5 = net taker buying = bullish
        norm = (buy_pct - 0.5) * 4  # Scale: 0.55 → +0.2
        self.signals.append(Signal("DERIVATIVES", "okx", "taker_buy_sell_ratio",
            round(buy_pct, 3), round(max(-1, min(1, norm)), 3), 0.6,
            f"Buy: ${buy/1e6:.0f}M, Sell: ${sell/1e6:.0f}M"))

    def _pull_okx_margin(self):
        d = self._get("https://www.okx.com/api/v5/rubik/stat/margin/loan-ratio?ccy=BTC&period=1D")
        if not d or not d.get("data"): return
        ratio = float(d["data"][0][1])
        prev = float(d["data"][1][1]) if len(d["data"]) > 1 else ratio
        # High margin ratio = leveraged longs = bearish (crowded). Declining = deleveraging = healthier
        norm = max(-1, min(1, (8 - ratio) / 5))  # 10.4 → -0.48 (bearish leverage)
        self.signals.append(Signal("DERIVATIVES", "okx", "margin_lending_ratio",
            ratio, round(norm, 3), 0.5, f"Ratio={ratio:.1f} (prev={prev:.1f})"))

    def _pull_deribit_pc_ratio(self):
        d = self._get("https://www.deribit.com/api/v2/public/get_book_summary_by_currency?currency=BTC&kind=option")
        if not d: return
        results = d.get("result", [])
        calls = [x for x in results if "C" in x["instrument_name"]]
        puts = [x for x in results if "P" in x["instrument_name"]]
        call_oi = sum(x["open_interest"] for x in calls)
        put_oi = sum(x["open_interest"] for x in puts)
        pc_ratio = put_oi / call_oi if call_oi > 0 else 1
        # High P/C = fear/hedging = contrarian bullish. Low P/C = complacency = bearish
        norm = max(-1, min(1, (pc_ratio - 0.7) * 3))
        self.signals.append(Signal("DERIVATIVES", "deribit", "btc_put_call_ratio",
            round(pc_ratio, 3), round(norm, 3), 0.8,
            f"Calls={call_oi:.0f} Puts={put_oi:.0f}"))

    def _pull_deribit_dvol(self):
        now_ms = int(datetime.now().timestamp() * 1000)
        d = self._get(f"https://www.deribit.com/api/v2/public/get_volatility_index_data?currency=BTC&resolution=3600&start_timestamp={now_ms - 86400000}&end_timestamp={now_ms}")
        if not d or not d.get("result", {}).get("data"): return
        data = d["result"]["data"]
        current = data[-1][4]  # Close
        prev_24h = data[0][4] if len(data) > 1 else current
        # Declining vol = bullish for longs (vol crush). Rising vol = uncertainty
        change = current - prev_24h
        norm = max(-1, min(1, -change / 5))  # 5pt drop → +1.0 bullish
        self.signals.append(Signal("DERIVATIVES", "deribit", "btc_dvol",
            round(current, 1), round(norm, 3), 0.7,
            f"DVOL={current:.1f}%, 24h change={change:+.1f}%"))

    def _pull_sec_insider(self):
        end = datetime.now().strftime("%Y-%m-%d")
        start = (datetime.now() - timedelta(days=7)).strftime("%Y-%m-%d")
        d = self._get(
            f"https://efts.sec.gov/LATEST/search-index?q=%22purchase%22&forms=4&dateRange=custom&startdt={start}&enddt={end}",
            headers={"User-Agent": "ProtelynxAI contact@protelynx.ai"})
        if not d: return
        count = d["hits"]["total"]["value"]
        # Baseline ~150-200/week. >250 = elevated insider buying
        norm = max(-1, min(1, (count - 175) / 150))
        self.signals.append(Signal("INSTITUTIONAL", "sec_edgar", "insider_purchases_7d",
            count, round(norm, 3), 0.8, f"{count} Form 4 purchase filings"))

    def _pull_treasury(self):
        d = self._get("https://api.fiscaldata.treasury.gov/services/api/fiscal_service/v2/accounting/od/avg_interest_rates?sort=-record_date&page[size]=5")
        if not d: return
        rates = {}
        for row in d["data"]:
            rates[row["security_desc"]] = float(row["avg_interest_rate_amt"])
        bills = rates.get("Treasury Bills", 0)
        notes = rates.get("Treasury Notes", 0)
        spread = notes - bills
        norm = max(-1, min(1, spread * 3))
        self.signals.append(Signal("MACRO", "treasury", "yield_curve_spread",
            round(spread, 3), round(norm, 3), 0.7,
            f"Bills={bills:.2f}%, Notes={notes:.2f}%, Spread={spread:+.3f}%"))

    def _pull_coingecko(self):
        d = self._get("https://api.coingecko.com/api/v3/global")
        if not d: return
        data = d["data"]
        change_24h = data["market_cap_change_percentage_24h_usd"]
        btc_dom = data["market_cap_percentage"]["btc"]
        # Positive 24h change = bullish momentum
        norm = max(-1, min(1, change_24h / 5))
        self.signals.append(Signal("SENTIMENT", "coingecko", "crypto_market_momentum",
            round(change_24h, 2), round(norm, 3), 0.5,
            f"Mcap change 24h: {change_24h:+.2f}%, BTC dom: {btc_dom:.1f}%"))

    def _pull_defi_tvl(self):
        d = self._get("https://api.llama.fi/v2/historicalChainTvl")
        if not d or len(d) < 2: return
        current = d[-1]["tvl"]
        week_ago = d[-8]["tvl"] if len(d) > 8 else d[0]["tvl"]
        change = (current - week_ago) / week_ago * 100
        norm = max(-1, min(1, change / 5))
        self.signals.append(Signal("ON_CHAIN", "defillama", "defi_tvl_trend",
            round(current / 1e9, 1), round(norm, 3), 0.5,
            f"TVL=${current/1e9:.1f}B, 7d change: {change:+.1f}%"))

    def _pull_mempool(self):
        d = self._get("https://mempool.space/api/v1/fees/recommended")
        if not d: return
        fast = d["fastestFee"]
        # Low fees = low network demand = not panic. Extremely low (<5) = quiet
        # High fees (>50) = congestion = high activity (could be bullish or panic)
        norm = 0.2 if fast < 10 else 0 if fast < 30 else -0.2
        self.signals.append(Signal("ON_CHAIN", "mempool", "btc_fee_level",
            fast, norm, 0.3, f"Fast={fast} sat/vB"))

    def _pull_btc_hashrate(self):
        d = self._get("https://mempool.space/api/v1/mining/hashrate/1w")
        if not d or not d.get("currentHashrate"): return
        hr = d["currentHashrate"] / 1e18
        diff = d.get("currentDifficulty", 0) / 1e12
        # Rising hashrate = miner confidence = bullish
        self.signals.append(Signal("ON_CHAIN", "mempool", "btc_hashrate",
            round(hr, 1), 0.2, 0.4, f"{hr:.0f} EH/s, Diff={diff:.1f}T"))

    def compute(self):
        cat_signals = {}
        for s in self.signals:
            cat_signals.setdefault(s.category, []).append(s)

        cat_scores = {}
        for cat, sigs in cat_signals.items():
            weighted = sum(s.normalized * s.confidence for s in sigs)
            total_conf = sum(s.confidence for s in sigs)
            cat_scores[cat] = weighted / total_conf if total_conf > 0 else 0

        composite = sum(cat_scores.get(c, 0) * w for c, w in self.WEIGHTS.items())

        # Direction agreement
        directions = [1 if v > 0 else -1 if v < 0 else 0 for v in cat_scores.values()]
        bullish = sum(1 for d in directions if d > 0)
        bearish = sum(1 for d in directions if d < 0)

        if composite > 0.15 and bullish >= 3:
            regime = "STRONG_ACCUMULATE"
            sizing = 2.0
        elif composite > 0.05:
            regime = "ACCUMULATE"
            sizing = 1.5
        elif composite > -0.05:
            regime = "NEUTRAL"
            sizing = 1.0
        elif composite > -0.15:
            regime = "REDUCE"
            sizing = 0.5
        else:
            regime = "RISK_OFF"
            sizing = 0.25

        return {
            "timestamp": datetime.now().isoformat(),
            "composite": round(composite, 4),
            "regime": regime,
            "sizing_multiplier": sizing,
            "category_scores": {k: round(v, 4) for k, v in cat_scores.items()},
            "bullish_categories": bullish,
            "bearish_categories": bearish,
            "total_signals": len(self.signals),
            "signals": [{
                "cat": s.category, "src": s.source, "name": s.name,
                "raw": s.raw_value, "norm": s.normalized, "conf": s.confidence, "note": s.note
            } for s in self.signals],
            "errors": self.errors,
        }


if __name__ == "__main__":
    engine = SignalStackerV2()
    engine.pull_all()
    result = engine.compute()
    print(json.dumps(result, indent=2))
    print(f"\n{'='*60}")
    print(f"REGIME: {result['regime']} | COMPOSITE: {result['composite']:+.4f} | SIZING: {result['sizing_multiplier']}x")
    print(f"Categories: {result['bullish_categories']} bullish / {result['bearish_categories']} bearish")
    print(f"Signals: {result['total_signals']} | Errors: {len(result['errors'])}")
    print(f"{'='*60}")
    for cat, score in sorted(result['category_scores'].items()):
        emoji = "🟢" if score > 0.1 else "🔴" if score < -0.1 else "🟡"
        print(f"  {emoji} {cat:15s}: {score:+.4f}")
