"""
UnusualWhales API Integration
Options flow data and unusual activity tracking
"""

import requests
from typing import Dict, List, Optional
from datetime import datetime, timedelta
import logging

logger = logging.getLogger(__name__)

class UnusualWhalesAPI:
    """Interface to UnusualWhales API for options flow data"""
    
    BASE_URL = "https://api.unusualwhales.com/api"
    
    def __init__(self, api_key: str):
        """Initialize with API key from TOOLS.md"""
        self.api_key = api_key
        self.session = requests.Session()
        self.session.headers.update({
            'Authorization': f'Bearer {api_key}',
            'Accept': 'application/json'
        })
    
    def get_unusual_options_flow(
        self,
        limit: int = 50,
        min_premium: float = 100000.0
    ) -> List[Dict]:
        """
        Get recent unusual options activity
        
        Args:
            limit: Max number of flows to return
            min_premium: Minimum premium threshold ($)
            
        Returns:
            List of unusual options flows with metadata
        """
        try:
            endpoint = f"{self.BASE_URL}/stock/unusual-options"
            params = {
                'limit': limit,
                'min_premium': min_premium
            }
            
            response = self.session.get(endpoint, params=params, timeout=30)
            response.raise_for_status()
            
            data = response.json()
            logger.info(f"Retrieved {len(data.get('data', []))} unusual options flows")
            
            return data.get('data', [])
            
        except requests.exceptions.RequestException as e:
            logger.error(f"UnusualWhales API error: {e}")
            return []
    
    def get_options_flow_by_ticker(
        self,
        ticker: str,
        days: int = 1
    ) -> List[Dict]:
        """
        Get options flow for specific ticker
        
        Args:
            ticker: Stock symbol (e.g., 'AAPL')
            days: Lookback period
            
        Returns:
            List of options flows for ticker
        """
        try:
            endpoint = f"{self.BASE_URL}/stock/{ticker}/options-flow"
            params = {
                'date_from': (datetime.now() - timedelta(days=days)).strftime('%Y-%m-%d')
            }
            
            response = self.session.get(endpoint, params=params, timeout=30)
            response.raise_for_status()
            
            data = response.json()
            logger.info(f"Retrieved options flow for {ticker}")
            
            return data.get('data', [])
            
        except requests.exceptions.RequestException as e:
            logger.error(f"Error fetching flow for {ticker}: {e}")
            return []
    
    def get_whale_trades(
        self,
        min_premium: float = 500000.0
    ) -> List[Dict]:
        """
        Get 'whale' trades (very large premium flows)
        
        Args:
            min_premium: Minimum premium threshold ($) for whale classification
            
        Returns:
            List of whale-sized options trades
        """
        flows = self.get_unusual_options_flow(limit=100, min_premium=min_premium)
        
        # Filter and enrich whale trades
        whale_trades = []
        for flow in flows:
            if flow.get('premium', 0) >= min_premium:
                whale_trades.append({
                    'ticker': flow.get('ticker'),
                    'premium': flow.get('premium'),
                    'contract_type': flow.get('call_put'),
                    'strike': flow.get('strike'),
                    'expiry': flow.get('expiry_date'),
                    'sentiment': flow.get('sentiment'),
                    'volume': flow.get('volume'),
                    'open_interest': flow.get('open_interest'),
                    'timestamp': flow.get('date')
                })
        
        logger.info(f"Found {len(whale_trades)} whale trades")
        return whale_trades
    
    def get_sentiment_signal(self, ticker: str) -> Optional[str]:
        """
        Derive trading sentiment from recent options flow
        
        Args:
            ticker: Stock symbol
            
        Returns:
            'BULLISH', 'BEARISH', or 'NEUTRAL'
        """
        flows = self.get_options_flow_by_ticker(ticker, days=1)
        
        if not flows:
            return None
        
        # Aggregate sentiment from flows
        call_premium = sum(f.get('premium', 0) for f in flows if f.get('call_put') == 'CALL')
        put_premium = sum(f.get('premium', 0) for f in flows if f.get('call_put') == 'PUT')
        
        total = call_premium + put_premium
        if total == 0:
            return 'NEUTRAL'
        
        call_ratio = call_premium / total
        
        if call_ratio > 0.65:
            return 'BULLISH'
        elif call_ratio < 0.35:
            return 'BEARISH'
        else:
            return 'NEUTRAL'


if __name__ == '__main__':
    # Test with API key from TOOLS.md
    API_KEY = "86bbd090-a255-48dd-b70d-1dce74280e5a"
    
    uw = UnusualWhalesAPI(API_KEY)
    
    # Test unusual flow retrieval
    print("Testing UnusualWhales API...")
    flows = uw.get_unusual_options_flow(limit=10)
    print(f"Retrieved {len(flows)} unusual flows")
    
    # Test sentiment for AAPL
    sentiment = uw.get_sentiment_signal('AAPL')
    print(f"AAPL sentiment: {sentiment}")
