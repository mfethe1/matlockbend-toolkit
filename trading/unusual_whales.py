"""
UnusualWhales API Integration
Fetches options flow, whale trades, and unusual activity
"""

import requests
from typing import List, Dict

try:
    # When imported as a package (e.g., import trading.unusual_whales)
    from .utils.http import (
        SimpleRateLimiter,
        RateLimitConfig,
        build_retrying_session,
        HttpMetrics,
        HttpMetricsConfig,
    )
except ImportError:  # pragma: no cover
    # When run from within the trading/ directory (e.g., python unusual_whales.py)
    from utils.http import (
        SimpleRateLimiter,
        RateLimitConfig,
        build_retrying_session,
        HttpMetrics,
        HttpMetricsConfig,
    )


def _to_float(value, default: float = 0.0) -> float:
    """Best-effort numeric coercion for API payloads."""
    if value is None:
        return default
    if isinstance(value, (int, float)):
        return float(value)
    try:
        return float(str(value).replace(",", "").strip())
    except (TypeError, ValueError):
        return default


# Fields that the UW API returns as strings but should be numeric.
_NUMERIC_FIELDS = frozenset({
    "total_premium", "premium", "volume_oi_ratio", "strike", "price",
    "ask", "bid", "total_bid_side_prem", "total_ask_side_prem",
    "iv_end", "iv_start", "underlying_price", "marketcap",
})


def _normalize_trade(trade: dict) -> dict:
    """Coerce known numeric string fields to float so downstream code never
    hits 'str vs int' comparison errors."""
    for key in _NUMERIC_FIELDS:
        if key in trade and isinstance(trade[key], str):
            trade[key] = _to_float(trade[key])
    return trade


def _normalize_trades(trades: list) -> list:
    """Normalize a list of trade dicts in-place and return it."""
    for t in trades:
        _normalize_trade(t)
    return trades

class UnusualWhalesClient:
    """Client for UnusualWhales API"""

    def __init__(
        self,
        api_key: str,
        base_url: str = "https://api.unusualwhales.com/api",
        *,
        min_interval_s: float = 0.25,
        retries: int = 3,
    ):
        self.api_key = api_key
        self.base_url = base_url
        self.headers = {"Authorization": f"Bearer {api_key}"}

        self._rl = SimpleRateLimiter(RateLimitConfig(min_interval_s=min_interval_s))

        self._metrics = HttpMetrics(HttpMetricsConfig(client_name="unusual_whales"))
        self._session = build_retrying_session(total=retries, backoff_factor=0.6, metrics=self._metrics)

    def _get(self, url: str, *, params: dict, timeout: float):
        self._rl.wait()
        return self._session.get(url, headers=self.headers, params=params, timeout=timeout)

    def flush_metrics(self):
        try:
            self._metrics.flush()
        except Exception:
            pass
    
    def get_options_flow(self, ticker: str, limit: int = 50) -> List[Dict]:
        """
        Get recent options flow for a ticker
        Returns list of options trades with size, premium, sentiment
        """
        try:
            url = f"{self.base_url}/option-trades/flow-alerts"
            # FIX: Use 'ticker_symbol' for filtering per v3 API docs
            params = {
                "ticker_symbol": ticker,
                "limit": limit
            }
            response = self._get(url, params=params, timeout=10)
            response.raise_for_status()
            data = response.json()
            
            if isinstance(data, dict) and 'data' in data:
                return _normalize_trades(data['data'])
            elif isinstance(data, list):
                return _normalize_trades(data)
            else:
                print(f"⚠️ Unexpected response format for {ticker}")
                return []
                
        except requests.exceptions.RequestException as e:
            print(f"❌ Error fetching flow for {ticker}: {e}")
            return []
    
    def get_whale_trades(self, min_premium: float = 100000) -> List[Dict]:
        """
        Get whale trades (large premium trades)
        """
        try:
            url = f"{self.base_url}/option-trades/flow-alerts"
            params = {
                "min_premium": min_premium,
                "limit": 100
            }
            response = self._get(url, params=params, timeout=10)
            response.raise_for_status()
            data = response.json()
            
            if isinstance(data, dict) and 'data' in data:
                return _normalize_trades(data['data'])
            elif isinstance(data, list):
                return _normalize_trades(data)
            else:
                return []
                
        except requests.exceptions.RequestException as e:
            print(f"❌ Error fetching whale trades: {e}")
            return []
    
    def analyze_flow_sentiment(self, ticker: str) -> Dict:
        """
        Analyze bullish vs bearish flow sentiment
        Returns: {
            'ticker': str,
            'bullish_volume': int,
            'bearish_volume': int,
            'net_premium': float,
            'sentiment': 'BULLISH'|'BEARISH'|'NEUTRAL'
        }
        """
        flow_data = self.get_options_flow(ticker, limit=100)
        
        if not flow_data:
            return {
                'ticker': ticker,
                'bullish_volume': 0,
                'bearish_volume': 0,
                'net_premium': 0.0,
                'sentiment': 'NEUTRAL',
                'confidence': 0.0
            }
        
        bullish_volume = 0
        bearish_volume = 0
        net_premium = 0.0
        
        for trade in flow_data:
            volume = _to_float(trade.get('volume', 0))

            # Support both legacy payloads (premium/option_type/sentiment) and v3 fields
            premium = _to_float(trade.get('total_premium', None))
            if premium == 0.0:
                premium = _to_float(trade.get('premium', 0))

            option_type = (
                trade.get('type')
                or trade.get('option_type')
                or ''
            )
            option_type = str(option_type).upper()

            ask_prem = _to_float(trade.get('total_ask_side_prem', 0))
            bid_prem = _to_float(trade.get('total_bid_side_prem', 0))

            # Preferred: infer direction from ask/bid premium when present
            if (ask_prem != 0.0) or (bid_prem != 0.0):
                if ask_prem > bid_prem:
                    # Buying at the ask
                    is_bullish = (option_type == 'CALL')
                elif bid_prem > ask_prem:
                    # Selling at the bid
                    is_bullish = (option_type == 'PUT')
                else:
                    # Equal/indeterminate
                    continue
            else:
                # Fallback: legacy sentiment field
                sentiment_field = str(trade.get('sentiment', '')).upper()
                is_bullish = (
                    (option_type == 'CALL' and sentiment_field in ['BULLISH', 'BUY']) or
                    (option_type == 'PUT' and sentiment_field in ['BEARISH', 'SELL', 'SHORT'])
                )
                # If we still can't infer, skip
                if not sentiment_field:
                    continue
            
            if is_bullish:
                bullish_volume += volume
                net_premium += premium
            else:
                bearish_volume += volume
                net_premium -= premium
        
        total_volume = bullish_volume + bearish_volume
        
        if total_volume == 0:
            sentiment = 'NEUTRAL'
            confidence = 0.0
        else:
            bullish_ratio = bullish_volume / total_volume
            if bullish_ratio > 0.6:
                sentiment = 'BULLISH'
                confidence = bullish_ratio
            elif bullish_ratio < 0.4:
                sentiment = 'BEARISH'
                confidence = 1.0 - bullish_ratio
            else:
                sentiment = 'NEUTRAL'
                confidence = 0.5
        
        return {
            'ticker': ticker,
            'bullish_volume': bullish_volume,
            'bearish_volume': bearish_volume,
            'net_premium': net_premium,
            'sentiment': sentiment,
            'confidence': confidence,
            'total_trades': len(flow_data)
        }
    
    def scan_high_activity(self, min_trades: int = 50) -> List[Dict]:
        """
        Scan for tickers with high options activity
        Returns list of tickers with unusual volume
        """
        try:
            # Get recent whale trades as a starting point
            whale_trades = self.get_whale_trades(min_premium=50000)
            
            # Count trades per ticker
            ticker_counts = {}
            for trade in whale_trades:
                ticker = (
                    trade.get('ticker')
                    or trade.get('ticker_symbol')
                    or trade.get('symbol')
                    or ''
                )
                ticker = str(ticker).upper().strip()
                if ticker:
                    ticker_counts[ticker] = ticker_counts.get(ticker, 0) + 1
            
            # Filter tickers with high activity
            high_activity = [
                {'ticker': ticker, 'trade_count': count}
                for ticker, count in ticker_counts.items()
                if count >= min_trades
            ]
            
            # Sort by activity
            high_activity.sort(key=lambda x: x['trade_count'], reverse=True)
            
            return high_activity[:20]  # Top 20
            
        except Exception as e:
            print(f"❌ Error scanning high activity: {e}")
            return []
    
    def get_confirmation_score(self, ticker: str) -> float:
        """
        Get confirmation score (0-100) based on flow analysis
        Higher score = more conviction in unusual activity
        """
        sentiment = self.analyze_flow_sentiment(ticker)
        
        # Factors:
        # 1. Volume (bullish or bearish dominance)
        # 2. Net premium flow
        # 3. Number of trades
        
        volume_score = sentiment['confidence'] * 40  # Max 40 points
        
        # Premium score (normalize to 0-30 range)
        abs_premium = abs(sentiment['net_premium'])
        premium_score = min(30, abs_premium / 100000 * 30)
        
        # Trade count score (normalize to 0-30 range)
        trade_score = min(30, sentiment['total_trades'] / 100 * 30)
        
        total_score = volume_score + premium_score + trade_score
        
        return total_score
