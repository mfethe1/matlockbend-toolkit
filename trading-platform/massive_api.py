"""
Massive.com API Integration
Trading platform, market data, and options analytics
"""

import requests
from typing import Dict, List, Optional
from datetime import datetime
import logging

logger = logging.getLogger(__name__)

class MassiveAPI:
    """Interface to Massive.com API for trading and market data"""
    
    BASE_URL = "https://api.massive.com/v1"
    
    def __init__(self, api_key: str):
        """Initialize with API key from TOOLS.md (Options Advanced Plan)"""
        self.api_key = api_key
        self.session = requests.Session()
        self.session.headers.update({
            'X-API-Key': api_key,
            'Accept': 'application/json'
        })
    
    def get_market_data(
        self,
        ticker: str,
        data_type: str = 'quote'
    ) -> Optional[Dict]:
        """
        Get real-time market data for a ticker
        
        Args:
            ticker: Stock symbol (e.g., 'AAPL')
            data_type: 'quote', 'ohlc', or 'fundamental'
            
        Returns:
            Market data dictionary or None on error
        """
        try:
            endpoint = f"{self.BASE_URL}/market/{data_type}/{ticker}"
            
            response = self.session.get(endpoint, timeout=30)
            response.raise_for_status()
            
            data = response.json()
            logger.info(f"Retrieved {data_type} data for {ticker}")
            
            return data
            
        except requests.exceptions.RequestException as e:
            logger.error(f"Massive.com API error for {ticker}: {e}")
            return None
    
    def get_options_chain(
        self,
        ticker: str,
        expiry: Optional[str] = None
    ) -> List[Dict]:
        """
        Get full options chain for a ticker
        
        Args:
            ticker: Stock symbol
            expiry: Optional expiry date filter (YYYY-MM-DD)
            
        Returns:
            List of options contracts with greeks
        """
        try:
            endpoint = f"{self.BASE_URL}/options/chain/{ticker}"
            params = {}
            if expiry:
                params['expiry'] = expiry
            
            response = self.session.get(endpoint, params=params, timeout=30)
            response.raise_for_status()
            
            data = response.json()
            logger.info(f"Retrieved options chain for {ticker}")
            
            return data.get('contracts', [])
            
        except requests.exceptions.RequestException as e:
            logger.error(f"Error fetching options chain for {ticker}: {e}")
            return []
    
    def get_implied_volatility(self, ticker: str) -> Optional[float]:
        """
        Get implied volatility (IV) for ticker
        
        Args:
            ticker: Stock symbol
            
        Returns:
            IV percentage or None
        """
        try:
            endpoint = f"{self.BASE_URL}/analytics/iv/{ticker}"
            
            response = self.session.get(endpoint, timeout=30)
            response.raise_for_status()
            
            data = response.json()
            iv = data.get('implied_volatility')
            
            logger.info(f"IV for {ticker}: {iv}%")
            return iv
            
        except requests.exceptions.RequestException as e:
            logger.error(f"Error fetching IV for {ticker}: {e}")
            return None
    
    def get_greeks(
        self,
        ticker: str,
        strike: float,
        expiry: str,
        option_type: str
    ) -> Optional[Dict]:
        """
        Get option greeks for specific contract
        
        Args:
            ticker: Stock symbol
            strike: Strike price
            expiry: Expiry date (YYYY-MM-DD)
            option_type: 'call' or 'put'
            
        Returns:
            Dict with delta, gamma, theta, vega, rho
        """
        try:
            endpoint = f"{self.BASE_URL}/options/greeks"
            params = {
                'ticker': ticker,
                'strike': strike,
                'expiry': expiry,
                'type': option_type
            }
            
            response = self.session.get(endpoint, params=params, timeout=30)
            response.raise_for_status()
            
            greeks = response.json()
            logger.info(f"Retrieved greeks for {ticker} {strike}{option_type[0].upper()}")
            
            return greeks
            
        except requests.exceptions.RequestException as e:
            logger.error(f"Error fetching greeks: {e}")
            return None
    
    def get_analyst_ratings(self, ticker: str) -> Optional[Dict]:
        """
        Get analyst consensus ratings and price targets
        
        Args:
            ticker: Stock symbol
            
        Returns:
            Dict with consensus rating, price target, and recommendations
        """
        try:
            endpoint = f"{self.BASE_URL}/analytics/ratings/{ticker}"
            
            response = self.session.get(endpoint, timeout=30)
            response.raise_for_status()
            
            ratings = response.json()
            logger.info(f"Retrieved analyst ratings for {ticker}")
            
            return ratings
            
        except requests.exceptions.RequestException as e:
            logger.error(f"Error fetching ratings for {ticker}: {e}")
            return None
    
    def screen_options(
        self,
        min_volume: int = 100,
        min_open_interest: int = 500,
        max_iv: float = 100.0,
        option_type: Optional[str] = None
    ) -> List[Dict]:
        """
        Screen options based on criteria
        
        Args:
            min_volume: Minimum daily volume
            min_open_interest: Minimum open interest
            max_iv: Maximum implied volatility %
            option_type: Filter by 'call' or 'put'
            
        Returns:
            List of matching options contracts
        """
        try:
            endpoint = f"{self.BASE_URL}/options/screener"
            params = {
                'min_volume': min_volume,
                'min_oi': min_open_interest,
                'max_iv': max_iv
            }
            if option_type:
                params['type'] = option_type
            
            response = self.session.get(endpoint, params=params, timeout=60)
            response.raise_for_status()
            
            data = response.json()
            contracts = data.get('results', [])
            
            logger.info(f"Screener found {len(contracts)} matching contracts")
            return contracts
            
        except requests.exceptions.RequestException as e:
            logger.error(f"Options screening error: {e}")
            return []


if __name__ == '__main__':
    # Test with API key from TOOLS.md (Options Advanced Plan)
    API_KEY = "uOtZLv0MxT_iRLpgAfZznnGipU5zdinO"
    
    massive = MassiveAPI(API_KEY)
    
    # Test market data retrieval
    print("Testing Massive.com API...")
    quote = massive.get_market_data('AAPL', 'quote')
    print(f"AAPL quote: {quote}")
    
    # Test IV
    iv = massive.get_implied_volatility('AAPL')
    print(f"AAPL IV: {iv}%")
    
    # Test options screener
    contracts = massive.screen_options(min_volume=1000, max_iv=80.0)
    print(f"Found {len(contracts)} liquid options")
