#!/usr/bin/env python3
"""
Signal stacking lab for Iteration 19/20.
Quant architecture: compute aligned layer scores, run divergence guards, and emit named strategy stacks.
"""
from __future__ import annotations

import json
import os
from collections import deque
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Dict, Optional, Tuple

import requests

from cot_zscore import get_cot_zscore
from market_technicals import get_technicals
from sec_insider import get_insider_sentiment as openinsider_sentiment


# --- env bootstrap -----------------------------------------------------------
def _load_env(path: str = '/Volumes/Edrive/Projects/Options_probability/.env'):
    if Path(path).exists():
        for line in Path(path).read_text().splitlines():
            if '=' in line and not line.startswith('#'):
                k, v = line.split('=', 1)
                os.environ.setdefault(k, v.strip())


_load_env()


@dataclass
class LayerScore:
    value: float       # standardized [-1, +1]
    raw: float
    confidence: float
    note: str


# ---------------------------------------------------------------------------
def score_finnhub_insider(symbol: str, token: Optional[str] = None, max_rows: int = 200) -> LayerScore:
    token = token or os.getenv('FINNHUB_API_KEY')
    if not token:
        return LayerScore(0.0, 0.0, 0.0, 'missing FINNHUB_API_KEY')

    url = f'https://finnhub.io/api/v1/stock/insider-transactions?symbol={symbol}&token={token}'
    try:
        payload = requests.get(url, timeout=12).json()
        rows = payload.get('data', [])[:max_rows]
        if not rows:
            return LayerScore(0.0, 0.5, 0.3, f'no insider rows for {symbol}')

        buy = sum(1 for r in rows if float(r.get('change', 0)) > 0)
        sell = sum(1 for r in rows if float(r.get('change', 0)) < 0)
        if buy + sell == 0:
            return LayerScore(0.0, 0.5, 0.2, f'zero-change rows={len(rows)}')

        buy_ratio = buy / (buy + sell)
        # centered around 55% to de-bias U.S. filing propensity toward sales in many datasets
        value = max(-1.0, min(1.0, (buy_ratio - 0.55) / 0.45))
        return LayerScore(round(value, 3), round(buy_ratio, 3), 0.8,
                          f'{symbol}: buys={buy} sells={sell} rows={len(rows)}')
    except Exception as e:
        return LayerScore(0.0, 0.0, 0.0, f'fetch fail: {e}')


def score_finnhub_news(symbol: str = 'BTC-USD', token: Optional[str] = None, days: int = 30) -> LayerScore:
    """Very lightweight headline polarity proxy from Finnhub company-news headlines."""
    token = token or os.getenv('FINNHUB_API_KEY')
    if not token:
        return LayerScore(0.0, 0.0, 0.0, 'missing FINNHUB_API_KEY')
    try:
        from datetime import timedelta
        to_dt = datetime.utcnow().date()
        frm_dt = to_dt - timedelta(days=days)
        url = (
            f'https://finnhub.io/api/v1/company-news?symbol={symbol}'
            f'&from={frm_dt}&to={to_dt}&token={token}'
        )
        payload = requests.get(url, timeout=12).json()
        if not payload:
            return LayerScore(0.0, 0.0, 0.2, 'Finnhub no news rows')

        pos = {'beat', 'beat', 'gain', 'up', 'surge', 'upgrade', 'beats', 'growth', 'record', 'profit'}
        neg = {'miss', 'miss', 'drop', 'down', 'cut', 'warn', 'lawsuit', 'risk', 'decline', 'loss', 'weak'}
        def row_score(t):
            tt = (t or '').lower()
            s = 0.0
            for w in pos:
                s += tt.count(w)
            for w in neg:
                s -= tt.count(w)
            return s

        scores = [row_score(r.get('headline', '')) for r in payload if isinstance(r, dict)]
        if not scores:
            return LayerScore(0.0, 0.0, 0.2, 'empty headlines')
        avg = sum(scores) / len(scores)
        value = max(-1.0, min(1.0, avg / 3.0))
        return LayerScore(value, avg, 0.45, f'finnhub headlines n={len(scores)}')
    except Exception as e:
        return LayerScore(0.0, 0.0, 0.0, f'finnhub-news fail: {e}')


def score_deribit_flow() -> LayerScore:
    """Use Deribit open-interest skew + dvvol shape as a crude flow proxy."""
    try:
        # Put/Call open interest skew (simple)
        book = requests.get('https://www.deribit.com/api/v2/public/get_book_summary_by_currency?currency=BTC&kind=option', timeout=12).json()
        if not book.get('result'):
            return LayerScore(0.0, 0.0, 0.0, 'deribit no book result')
        calls = sum(x.get('open_interest', 0) for x in book['result'] if 'C' in x.get('instrument_name', ''))
        puts = sum(x.get('open_interest', 0) for x in book['result'] if 'P' in x.get('instrument_name', ''))

        # P/C OI ratio above 1 indicates bullish (call demand), below 1 bearish
        if calls <= 0:
            skew = 0.0
        else:
            skew = puts / calls

        value = max(-1.0, min(1.0, (skew - 0.9) * 2.0))
        return LayerScore(round(value, 3), round(skew, 4), 0.7, f'Deribit puts/calls OI={skew:.3f}')
    except Exception as e:
        return LayerScore(0.0, 0.0, 0.0, f'deribit fail: {e}')


def score_reddit_proxy(subreddit: str = 'wallstreetbets', limit: int = 30) -> LayerScore:
    """Best-effort Reddit sentiment via public JSON endpoint."""
    try:
        url = f'https://www.reddit.com/r/{subreddit}/new.json?limit={limit}'
        payload = requests.get(url, headers={'User-Agent':'Mozilla/5.0'}, timeout=12)
        if payload.status_code != 200:
            return LayerScore(0.0, 0.0, 0.1, f'reddit blocked status={payload.status_code}')

        data = payload.json().get('data', {}).get('children', [])
        if not data:
            return LayerScore(0.0, 0.0, 0.2, 'reddit no posts')

        titles = [p.get('data', {}).get('title', '') for p in data]
        pos = {'moon', 'diamond', 'gme', 'calls', 'pump', 'long', 'buy', 'up', 'green', 'gain', 'breakout'}
        neg = {'call', 'puts', 'dump', 'crash', 'short', 'down', 'red', 'bear', 'yolo', 'dip', 'sell'}
        score = 0
        for t in titles:
            tt = t.lower()
            for w in pos:
                score += tt.count(w)
            for w in neg:
                score -= tt.count(w)
        norm = max(-1.0, min(1.0, score / 20.0))
        return LayerScore(norm, score, 0.45, f'reddit posts={len(data)}')
    except Exception as e:
        return LayerScore(0.0, 0.0, 0.0, f'reddit fail: {e}')


class SignalStackEngine:
    """Layer scorer + rolling correlation + strategy selector."""

    def __init__(self, history_len: int = 60):
        self.history: deque[Dict[str, float]] = deque(maxlen=history_len)

    @staticmethod
    def _standardize(name: str, score: float, clip: float = 1.0) -> float:
        return max(-clip, min(clip, score))

    def append(self, row: Dict[str, float]):
        self.history.append(row)

    @property
    def sample_count(self) -> int:
        return len(self.history)

    def roll_corr(self, k1: str, k2: str) -> float:
        """Dependency-free Pearson correlation over stored history."""
        if len(self.history) < 20:
            return 0.0
        xs, ys = zip(*[(h.get(k1, 0.0), h.get(k2, 0.0)) for h in self.history if k1 in h and k2 in h])
        n = len(xs)
        if n < 10:
            return 0.0
        mx, my = sum(xs) / n, sum(ys) / n
        cov = sum((a - mx) * (b - my) for a, b in zip(xs, ys))
        va = sum((a - mx) ** 2 for a in xs)
        vb = sum((b - my) ** 2 for b in ys)
        den = (va * vb) ** 0.5
        return 0.0 if den == 0 else cov / den

    def divergence_guard(self, row: Dict[str, float]) -> bool:
        # divergence = technical break + negative flow + negative sentiment
        return (row.get('TECHNICAL', 0) > 0.55 and row.get('DERIVATIVES', 0) < -0.15 and row.get('SENTIMENT', 0) < -0.15)

    def select_stack(self, row: Dict[str, float]) -> Dict[str, object]:
        """Return stack name + confidence + size multiplier."""
        cot = row.get('COT', 0.0)
        tech = row.get('TECHNICAL', 0.0)
        flow = row.get('DERIVATIVES', 0.0)
        sent = row.get('SENTIMENT', 0.0)
        insider = row.get('INSTITUTIONAL', 0.0)
        macro = row.get('MACRO', 0.0)
        social = row.get('SOCIAL', 0.0)

        # Hard gates first
        if self.divergence_guard(row):
            return {'stack': 'DIVERGENCE_FADE', 'size_mult': 0.0, 'confidence': 0.85,
                    'reason': 'Technical breakout without flow or sentiment support'}

        # High conviction breakout stack
        if flow > 0.30 and insider > 0.20 and social > 0.15 and tech > 0.40:
            return {'stack': 'STACK_UW_FLOW_INSIDER_SOCIAL_BREAKOUT_LONG', 'size_mult': 1.35,
                    'confidence': min(1.0, 0.5 + 0.5 * (0.35 + sent)),
                    'reason': 'UW/flow + insider + social + tech agree on upside'}

        # Reversal stack from positioning + confirmation
        if cot <= -1.3 and tech > 0.25 and social > 0.0:
            return {'stack': 'STACK_COT_REVERSION_LONG', 'size_mult': 1.2,
                    'confidence': 0.72, 'reason': 'COT extreme short + technical/positive social repricing'}
        if cot >= 1.3 and tech < -0.25 and social < 0.0:
            return {'stack': 'STACK_COT_REVERSION_SHORT', 'size_mult': 1.15,
                    'confidence': 0.7, 'reason': 'COT extreme long + bearish technical + negative social'}

        # Social-confirmed momentum continuation
        if sent > 0.2 and social > 0.2 and tech > 0.20 and flow > 0.05:
            return {'stack': 'STACK_SENTIMENT_FLOW_CONTINUATION_LONG', 'size_mult': 1.0,
                    'confidence': 0.55, 'reason': 'Sentiment + social + flow alignment'}
        if sent < -0.2 and social < -0.2 and flow < -0.05 and tech < 0.10:
            return {'stack': 'STACK_SENTIMENT_FLOW_CONTINUATION_SHORT', 'size_mult': 1.0,
                    'confidence': 0.55, 'reason': 'Negative sentiment/social + flow + weak technicals'}

        # macro noise filter
        if macro < -0.3 and tech < 0:
            return {'stack': 'WAIT_NOISE', 'size_mult': 0.0, 'confidence': 0.65,
                    'reason': 'Macro regime is hostile to weak technical edge'}

        # fallback
        c = row.get('COMPOSITE', 0.0)
        if c > 0.35:
            return {'stack': 'TREND_LONG', 'size_mult': 0.9, 'confidence': 0.48, 'reason': 'Directional composite long'}
        if c < -0.35:
            return {'stack': 'TREND_SHORT', 'size_mult': 0.9, 'confidence': 0.48, 'reason': 'Directional composite short'}
        return {'stack': 'WAIT_RANGE', 'size_mult': 0.0, 'confidence': 0.35, 'reason': 'No high-conviction blend'}

    def score_snapshot(self) -> Dict[str, LayerScore]:
        """Build all implemented layers for BTC-equivalent symbol mix."""
        layers: Dict[str, LayerScore] = {}

        # 1) Technicals from stooq
        t = get_technicals('BTC')
        if 'error' in t:
            layers['TECHNICAL'] = LayerScore(0.0, 0.0, 0.2, f"technicals error: {t['error']}")
        else:
            layers['TECHNICAL'] = LayerScore(self._standardize('TECHNICAL', float(t['score'])),
                                            round(float(t['score']), 3), 0.8,
                                            f"BTC price={t['price']} rsi={round(t['rsi'],2)}")

        # 2) Sentiment from fear&greed proxy (existing)
        try:
            fg = requests.get('https://api.alternative.me/fng/?limit=1', timeout=10).json()
            v = int(fg['data'][0]['value'])
            # Extreme fear is contrarian bullish
            layers['SENTIMENT'] = LayerScore(self._standardize('SENTIMENT', (50 - v) / 50), v, 0.7, 'extreme fear-greed')
        except Exception:
            layers['SENTIMENT'] = LayerScore(0.0, 50, 0.2, 'fng fetch fail')

        # 3) Institutional with Finnhub (preferred) and fallback to OpenInsider
        ih = score_finnhub_insider('AAPL')
        if ih.confidence >= 0.5:
            layers['INSTITUTIONAL'] = ih
        else:
            score, buys, sells, note = openinsider_sentiment()
            layers['INSTITUTIONAL'] = LayerScore(score, score, 0.4, note + f' | buys={buys} sells={sells}')

        # 4) Social signal
        layers['SOCIAL'] = score_finnhub_news(symbol='BTC-USD')

        # 5) Macro (yield spread proxy)
        try:
            # lightweight fallback due lab scope; production uses fiscaldata endpoint
            layers['MACRO'] = LayerScore(0.0, 0.0, 0.6, 'macro disabled in lab; connect fiscaldata endpoint')
        except Exception as e:
            layers['MACRO'] = LayerScore(0.0, 0.0, 0.2, f'macro fail: {e}')

        # 6) COT from BTC legacy contract
        cot = get_cot_zscore(commodity='BITCOIN')
        if 'error' in cot:
            layers['COT'] = LayerScore(0.0, 0.0, 0.2, f"COT error: {cot['error']}")
        else:
            z = cot['z_score_6mo']
            layers['COT'] = LayerScore(-1.0 if z >= 1.5 else (1.0 if z <= -1.5 else 0.0),
                                          float(z), 0.9,
                                          f"cot_z={z}")

        # 7) Derivatives / options-flow proxy
        layers['DERIVATIVES'] = score_deribit_flow()

        # Flatten to composite dict and persist
        row = {k: v.value * v.confidence for k, v in layers.items()}
        # light weight equal-weight synthetic composite for stack routing
        row['COMPOSITE'] = sum(row.values()) / len([k for k in row if k != 'COMPOSITE']) if row else 0.0

        # store history
        self.append(row)

        decision = self.select_stack(row)
        return layers | {'COMPOSITE': LayerScore(self._standardize('COMPOSITE', row['COMPOSITE']),
                                                row['COMPOSITE'], 1.0, 'row mean'),
                       'SIGNAL_ROUTER': LayerScore(decision['confidence'], decision['confidence'], decision['confidence'],
                                                  json.dumps({'stack': decision['stack'], 'size_mult': decision['size_mult'], 'reason': decision['reason']}))}

    def run_once(self, symbol='BTC') -> Dict[str, object]:
        layers = self.score_snapshot()
        flat = {k: v.value for k, v in layers.items()}

        # route decision already computed above but keep explicit parse for readability
        decision = {}
        try:
            note = layers['SIGNAL_ROUTER'].note
            decision = json.loads(note)
        except Exception:
            decision = {'stack': 'WAIT_RANGE', 'size_mult': 0.0, 'confidence': 0.35, 'reason': 'router fallback'}

        corr = {
            'cot_tech': self.roll_corr('COT', 'TECHNICAL'),
            'cot_sent': self.roll_corr('COT', 'SENTIMENT'),
            'tech_flow': self.roll_corr('TECHNICAL', 'DERIVATIVES')
        }
        return {
            'stack': decision['stack'],
            'size_mult': round(float(decision.get('size_mult', 0.0)), 3),
            'confidence': round(float(decision.get('confidence', 0.35)), 3),
            'reason': decision.get('reason', 'n/a'),
            'layers': {k: {'value': round(v.value, 3), 'raw': v.raw, 'conf': v.confidence, 'note': v.note} for k, v in layers.items()},
            'roll_corr': {k: round(v, 3) for k, v in corr.items()},
            'samples': self.sample_count
        }


if __name__ == '__main__':
    engine = SignalStackEngine()
    out = engine.run_once()
    print(json.dumps(out, indent=2))
