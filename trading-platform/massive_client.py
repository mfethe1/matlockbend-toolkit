"""
Massive.com API Integration (formerly Polygon.io)
Fetches market data, options chains, and Greeks
"""

import requests
from typing import List, Dict, Optional
from datetime import datetime, timedelta

try:
    # When imported as a package (e.g., import trading.massive_client)
    from .utils.http import (
        SimpleRateLimiter,
        RateLimitConfig,
        build_retrying_session,
        HttpMetrics,
        HttpMetricsConfig,
    )
except ImportError:  # pragma: no cover
    # When run from within the trading/ directory
    from utils.http import (
        SimpleRateLimiter,
        RateLimitConfig,
        build_retrying_session,
        HttpMetrics,
        HttpMetricsConfig,
    )

class MassiveClient:
    """Client for Massive.com market data API"""

    def __init__(
        self,
        api_key: str,
        base_url: str = "https://api.massive.com",
        *,
        min_interval_s: float = 0.15,
        retries: int = 3,
    ):
        self.api_key = api_key
        self.base_url = base_url

        # Gentle throttling: multiple cron jobs may share the same API key.
        self._rl = SimpleRateLimiter(RateLimitConfig(min_interval_s=min_interval_s))

        self._metrics = HttpMetrics(HttpMetricsConfig(client_name="massive"))
        self._session = build_retrying_session(total=retries, backoff_factor=0.5, metrics=self._metrics)

    def _get(self, url: str, *, params: dict, timeout: float):
        self._rl.wait()
        return self._session.get(url, params=params, timeout=timeout)

    def flush_metrics(self):
        try:
            self._metrics.flush()
        except Exception:
            pass
    
    def get_options_chain(self, ticker: str, expiration_gte: str = None, expiration_lte: str = None) -> List[Dict]:
        """
        Get options chain for a ticker
        Args:
            ticker: Stock symbol (e.g., 'SPY')
            expiration_gte: Min expiration date (YYYY-MM-DD)
            expiration_lte: Max expiration date (YYYY-MM-DD)
        """
        try:
            url = f"{self.base_url}/v3/reference/options/contracts"
            params = {
                "underlying_ticker": ticker,
                "apiKey": self.api_key,
                "limit": 1000
            }
            
            if expiration_gte:
                params["expiration_date.gte"] = expiration_gte
            if expiration_lte:
                params["expiration_date.lte"] = expiration_lte
            
            response = self._get(url, params=params, timeout=15)
            response.raise_for_status()
            data = response.json()
            
            return data.get('results', [])
            
        except requests.exceptions.RequestException as e:
            print(f"❌ Error fetching options chain for {ticker}: {e}")
            return []
    
    def _build_option_ticker(self, ticker: str, strike: float, expiration: str, option_type: str) -> str:
        """Build OCC-formatted option ticker used by Massive snapshots."""
        # Standardize SPXW (S&P 500 Weekly) which is often reported as SPX by flow providers
        if ticker == "SPX":
            ticker = "SPXW"

        normalized_type = option_type.lower().strip()
        if normalized_type not in {"call", "put"}:
            raise ValueError(f"Invalid option_type '{option_type}'. Expected 'call' or 'put'.")

        # OCC/Polygon option tickers use YYMMDD (not YYYYMMDD)
        exp_formatted = expiration.replace('-', '')[2:]  # YYMMDD
        # OCC strike format is 1/1000th with zero padding to 8 chars.
        strike_formatted = f"{int(round(strike * 1000)):08d}"
        opt_type = 'C' if normalized_type == 'call' else 'P'

        return f"O:{ticker}{exp_formatted}{opt_type}{strike_formatted}"

    def get_options_snapshot(self, ticker: str, strike: float, expiration: str, option_type: str) -> Optional[Dict]:
        """
        Get real-time options snapshot with Greeks
        Args:
            ticker: Stock symbol
            strike: Strike price
            expiration: Expiration date (YYYY-MM-DD)
            option_type: 'call' or 'put'
        """
        try:
            option_ticker = self._build_option_ticker(ticker, strike, expiration, option_type)

            # Massive/Polygon snapshot routes can 404 if the option ticker contains ':' and isn't URL-encoded.
            # Encode the full contract ticker as a path segment.
            from urllib.parse import quote

            encoded = quote(option_ticker, safe="")
            url = f"{self.base_url}/v3/snapshot/options/{ticker}/{encoded}"
            params = {"apiKey": self.api_key}

            response = self._get(url, params=params, timeout=10)
            response.raise_for_status()
            data = response.json()

            return data.get('results', {})

        except ValueError as e:
            print(f"❌ {e}")
            return None
        except requests.exceptions.HTTPError as e:
            if e.response is not None and e.response.status_code == 403:
                print(f"⚠️ Massive 403: options snapshots not available on current plan. Use ORATS for Greeks/IV.")
            else:
                print(f"❌ Error fetching options snapshot: {e}")
            return None
        except requests.exceptions.RequestException as e:
            print(f"❌ Error fetching options snapshot: {e}")
            return None
    
    def get_stock_quote(self, ticker: str) -> Optional[Dict]:
        """Get stock quote via previous-day aggregates (our tier supports /v2/aggs, NOT snapshots)."""
        try:
            url = f"{self.base_url}/v2/aggs/ticker/{ticker}/prev"
            params = {"apiKey": self.api_key}

            response = self._get(url, params=params, timeout=10)
            response.raise_for_status()
            data = response.json()

            results = data.get('results', [])
            if not results:
                print(f"⚠️ Massive: no aggs data for {ticker}")
                return None

            bar = results[0]
            return {
                'ticker': ticker,
                'day': {
                    'c': bar.get('c', 0.0),
                    'o': bar.get('o', 0.0),
                    'h': bar.get('h', 0.0),
                    'l': bar.get('l', 0.0),
                    'v': bar.get('v', 0),
                    'vw': bar.get('vw', 0.0),
                }
            }
            
        except requests.exceptions.RequestException as e:
            print(f"❌ Error fetching stock quote for {ticker}: {e}")
            return None
    
    def calculate_iv_rank(self, ticker: str, current_iv: float, days_lookback: int = 252) -> float:
        """
        Calculate IV Rank (where current IV sits in 52-week range)
        Returns: 0-100 (100 = highest IV in past year)
        """
        try:
            # Get historical IV data
            end_date = datetime.now()
            start_date = end_date - timedelta(days=days_lookback)
            
            # Note: This would require historical IV data from Massive/Polygon
            # For MVP, we can estimate or use a separate data source
            # Placeholder implementation:
            
            # In production, fetch actual historical IV data here
            # For now, return a placeholder calculation
            return 50.0  # Neutral IV rank
            
        except Exception as e:
            print(f"❌ Error calculating IV rank for {ticker}: {e}")
            return 50.0
    
    def get_greeks(self, ticker: str, strike: float, expiration: str, option_type: str) -> Optional[Dict]:
        """
        Get options Greeks (delta, gamma, theta, vega)
        """
        snapshot = self.get_options_snapshot(ticker, strike, expiration, option_type)
        
        if not snapshot:
            return None
        
        greeks = snapshot.get('greeks', {})
        
        last_quote = snapshot.get('last_quote', {}) or {}
        bid = last_quote.get('bid', 0.0) or 0.0
        ask = last_quote.get('ask', 0.0) or 0.0
        mid = (bid + ask) / 2.0 if (bid and ask) else (bid or ask or 0.0)
        spread = (ask - bid) if (bid and ask) else 0.0
        spread_pct = (spread / mid) if mid else 0.0

        return {
            'delta': greeks.get('delta', 0.0),
            'gamma': greeks.get('gamma', 0.0),
            'theta': greeks.get('theta', 0.0),
            'vega': greeks.get('vega', 0.0),
            'implied_volatility': snapshot.get('implied_volatility', 0.0),
            'last_quote': last_quote,
            # Convenience fields (used by scoring/filters)
            'bid': bid,
            'ask': ask,
            'mid': mid,
            'spread': spread,
            'spread_pct': spread_pct,
        }
    
    def find_high_iv_stocks(self, min_iv_rank: float = 50.0) -> List[Dict]:
        """
        Scan for stocks with high IV rank
        Returns list of high IV candidates
        """
        # Note: This would require a comprehensive scan
        # For MVP, we can use a predefined watchlist or integrate with UnusualWhales
        
        # Placeholder implementation with common high-volatility tickers
        watchlist = ['SPY', 'QQQ', 'IWM', 'TSLA', 'NVDA', 'AMD', 'AAPL', 'MSFT', 
                    'AMZN', 'META', 'GOOGL', 'NFLX', 'COIN', 'MARA', 'RIOT']
        
        high_iv_stocks = []
        
        for ticker in watchlist:
            quote = self.get_stock_quote(ticker)
            if quote:
                # In production, get actual IV rank
                # For now, use placeholder
                iv_rank = 60.0  # Placeholder
                
                if iv_rank >= min_iv_rank:
                    high_iv_stocks.append({
                        'ticker': ticker,
                        'iv_rank': iv_rank,
                        'last_price': quote.get('day', {}).get('c', 0.0),
                        'volume': quote.get('day', {}).get('v', 0)
                    })
        
        return high_iv_stocks
    
    def get_delta_for_strike_selection(self, ticker: str, target_delta: float, option_type: str,
                                      expiration_gte: str = None) -> Optional[Dict]:
        """
        Find option contract closest to target delta
        Used for selecting strikes (e.g., 0.30 delta for credit spreads)
        """
        chain = self.get_options_chain(ticker, expiration_gte=expiration_gte)
        
        if not chain:
            return None
        
        best_match = None
        min_delta_diff = float('inf')
        
        for contract in chain:
            if contract.get('contract_type', '').lower() != option_type.lower():
                continue
            
            strike = contract.get('strike_price', 0)
            expiration = contract.get('expiration_date', '')
            
            greeks = self.get_greeks(ticker, strike, expiration, option_type)
            
            if greeks:
                delta = abs(greeks['delta'])
                delta_diff = abs(delta - target_delta)
                
                if delta_diff < min_delta_diff:
                    min_delta_diff = delta_diff
                    best_match = {
                        'contract': contract,
                        'greeks': greeks,
                        'delta_diff': delta_diff
                    }
        
        return best_match
