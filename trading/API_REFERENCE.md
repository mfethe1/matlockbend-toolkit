# API Reference - Trading Bot

## Table of Contents
1. [Risk Manager](#risk-manager)
2. [UnusualWhales Client](#unusualwhales-client)
3. [Massive Client](#massive-client)
4. [Configuration](#configuration)

---

## Risk Manager

### `RiskManager`

Manages position sizing, risk limits, and portfolio tracking.

#### Methods

##### `can_open_position(ticker: str, risk: float) -> bool`
Check if a new position can be opened within risk limits.

**Parameters:**
- `ticker` (str): Stock ticker symbol
- `risk` (float): Dollar amount at risk ($500-$5,000)

**Returns:**
- `bool`: True if position can be opened

**Example:**
```python
from risk_manager import RiskManager

manager = RiskManager()
if manager.can_open_position('AAPL', 2000):
    print("✅ Position approved")
else:
    print("❌ Risk limit exceeded")
```

##### `open_position(ticker: str, risk: float, entry_price: float, **kwargs)`
Open a new position and update state.

**Parameters:**
- `ticker` (str): Stock ticker
- `risk` (float): Dollar risk amount
- `entry_price` (float): Entry price per share
- `**kwargs`: Additional position metadata (strike, expiry, option_type, etc.)

**Example:**
```python
manager.open_position(
    ticker='TSLA',
    risk=3000,
    entry_price=200.50,
    strike=210,
    expiry='2026-03-20',
    option_type='CALL'
)
```

##### `close_position(ticker: str, exit_price: float) -> dict`
Close an existing position and calculate P&L.

**Parameters:**
- `ticker` (str): Ticker to close
- `exit_price` (float): Exit price

**Returns:**
- `dict`: Position data with realized P&L

**Example:**
```python
result = manager.close_position('TSLA', exit_price=215.00)
print(f"P&L: ${result['realized_pnl']:.2f}")
```

##### `get_total_risk() -> float`
Get total dollar amount at risk across all positions.

**Returns:**
- `float`: Total risk in dollars

##### `get_active_positions() -> List[dict]`
Get all open positions.

**Returns:**
- `List[dict]`: List of position dictionaries

##### `check_kill_switch() -> bool`
Check if daily loss limit has been hit.

**Returns:**
- `bool`: True if kill-switch triggered

**Example:**
```python
if manager.check_kill_switch():
    print("🚨 Daily loss limit hit - stop trading!")
```

---

## UnusualWhales Client

### `UnusualWhalesClient`

Interface to UnusualWhales options flow data.

#### Constructor
```python
UnusualWhalesClient(api_key: str, base_url: str = "https://api.unusualwhales.com/api")
```

#### Methods

##### `get_options_flow(ticker: str, limit: int = 50) -> List[dict]`
Fetch recent options flow for a ticker.

**Parameters:**
- `ticker` (str): Stock ticker
- `limit` (int): Max number of records (default 50)

**Returns:**
- `List[dict]`: Flow records with premium, volume, sentiment

**Example:**
```python
from unusual_whales import UnusualWhalesClient
from config import config

client = UnusualWhalesClient(config.unusual_whales_api_key)
flow = client.get_options_flow('AAPL', limit=20)

for trade in flow:
    print(f"{trade['ticker']}: ${trade['total_premium']:,.0f} premium")
```

##### `get_whale_trades(min_premium: float = 100000) -> List[dict]`
Get large institutional trades (whales).

**Parameters:**
- `min_premium` (float): Minimum premium in dollars (default $100k)

**Returns:**
- `List[dict]`: Whale trades

##### `analyze_flow_sentiment(ticker: str) -> dict`
Analyze bullish vs bearish flow sentiment.

**Parameters:**
- `ticker` (str): Ticker to analyze

**Returns:**
- `dict`: Sentiment analysis with confidence score

**Response Format:**
```python
{
    'ticker': 'AAPL',
    'bullish_volume': 15000,
    'bearish_volume': 8000,
    'net_premium': 2500000.0,
    'sentiment': 'BULLISH',
    'confidence': 0.65,
    'total_trades': 120
}
```

##### `get_confirmation_score(ticker: str) -> float`
Get flow confirmation score (0-100).

**Returns:**
- `float`: Score from 0-100 (higher = more conviction)

**Example:**
```python
score = client.get_confirmation_score('NVDA')
if score > 70:
    print(f"✅ High conviction: {score:.1f}/100")
```

---

## Massive Client

### `MassiveClient`

Interface to Massive.com (formerly Polygon.io) for market data and Greeks.

#### Constructor
```python
MassiveClient(api_key: str, base_url: str = "https://api.massive.com")
```

#### Methods

##### `get_options_chain(ticker: str, expiry: str = None) -> List[dict]`
Fetch options chain for a ticker.

**Parameters:**
- `ticker` (str): Stock ticker
- `expiry` (str): Optional expiry date (YYYY-MM-DD)

**Returns:**
- `List[dict]`: Options contracts with strikes, bids, asks

**Example:**
```python
from massive_client import MassiveClient
from config import config

client = MassiveClient(config.massive_api_key)
chain = client.get_options_chain('SPY', expiry='2026-03-20')

for option in chain[:5]:
    print(f"{option['strike']} {option['option_type']}: ${option['bid']}-${option['ask']}")
```

##### `get_greeks(ticker: str, strike: float, expiry: str, option_type: str) -> dict`
Get option Greeks (delta, gamma, theta, vega, IV).

**Parameters:**
- `ticker` (str): Stock ticker
- `strike` (float): Strike price
- `expiry` (str): Expiry date (YYYY-MM-DD)
- `option_type` (str): 'CALL' or 'PUT'

**Returns:**
- `dict`: Greeks dictionary

**Response Format:**
```python
{
    'delta': 0.65,
    'gamma': 0.03,
    'theta': -0.15,
    'vega': 0.25,
    'implied_volatility': 0.32
}
```

##### `get_iv_rank(ticker: str) -> float`
Get IV rank (0-100) for a ticker.

**Parameters:**
- `ticker` (str): Stock ticker

**Returns:**
- `float`: IV rank (0-100 scale)

**Example:**
```python
iv_rank = client.get_iv_rank('TSLA')
if iv_rank > 70:
    print(f"High IV environment: {iv_rank:.1f}/100")
```

##### `scan_high_iv() -> List[dict]`
Scan for high IV rank tickers (>70).

**Returns:**
- `List[dict]`: Tickers with high IV

---

## Configuration

### `TradingConfig`

Configuration dataclass for trading bot parameters.

#### Fields

##### Risk Management
```python
min_risk_per_position: int = 500   # Minimum $500
max_risk_per_position: int = 5000  # Maximum $5,000
aggregate_open_risk: int = 15000   # Max $15K total
daily_kill_switch: int = -2000     # -$2K stop loss
max_concurrent_positions: int = 5  # Max 5 positions
```

##### Trading Parameters
```python
min_iv_rank: float = 50.0          # Min IV rank for scanners
min_option_volume: int = 100       # Min daily volume
max_spread_width: float = 0.10     # Max 10% bid-ask spread
```

##### Agent Oversight
```python
require_approval: bool = True      # Agent must approve trades
log_all_decisions: bool = True     # Log all decisions
```

#### Environment Variables

Override config with environment variables:

```bash
export UNUSUAL_WHALES_API_KEY="your-key-here"
export MASSIVE_API_KEY="your-key-here"
```

#### Usage
```python
from config import config

# Validate config
config.validate()

# Access values
print(f"Max risk per position: ${config.max_risk_per_position:,}")
print(f"API key: {config.unusual_whales_api_key[:10]}...")
```

---

## Error Handling

### API Errors

All API clients handle errors gracefully:

```python
try:
    flow = client.get_options_flow('INVALID')
except requests.exceptions.RequestException as e:
    print(f"API error: {e}")
    # Returns empty list instead of raising
```

### Risk Manager Errors

```python
# Position limits
if not manager.can_open_position('AAPL', 10000):
    # Handle rejection
    print("❌ Position size too large")

# Kill switch
if manager.check_kill_switch():
    # Stop all trading
    print("🚨 Daily loss limit hit")
```

---

## Rate Limiting

### UnusualWhales
- Default: No explicit limit in client
- Recommendation: 1 request per second

### Massive.com
- Rate limit depends on plan
- Client includes automatic retry with backoff

---

## Logging

Enable debug logging:

```python
import logging

logging.basicConfig(
    level=logging.DEBUG,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)

# Now all API calls and risk checks will log
client = UnusualWhalesClient(api_key)
```

---

## Common Workflows

### 1. Scan for Opportunities
```python
# Find high IV tickers
massive = MassiveClient(config.massive_api_key)
high_iv = massive.scan_high_iv()

# Check flow for confirmation
uw = UnusualWhalesClient(config.unusual_whales_api_key)
for ticker_data in high_iv:
    ticker = ticker_data['ticker']
    score = uw.get_confirmation_score(ticker)
    if score > 70:
        print(f"✅ {ticker}: IV={ticker_data['iv_rank']:.0f}, Flow={score:.0f}")
```

### 2. Open Position with Risk Check
```python
risk_mgr = RiskManager()
ticker = 'NVDA'
risk = 3000

if risk_mgr.can_open_position(ticker, risk):
    # Get entry details
    chain = massive.get_options_chain(ticker)
    option = chain[0]  # Choose best option
    
    # Open position
    risk_mgr.open_position(
        ticker=ticker,
        risk=risk,
        entry_price=option['bid'],
        strike=option['strike'],
        expiry=option['expiry']
    )
    print(f"✅ Opened {ticker} position")
```

### 3. Monitor and Close
```python
# Check P&L
positions = risk_mgr.get_active_positions()
for pos in positions:
    # Get current price
    current_price = get_current_price(pos['ticker'])
    
    # Calculate unrealized P&L
    pnl = (current_price - pos['entry_price']) * pos['quantity']
    
    # Close if profit target hit
    if pnl > pos['risk'] * 2:  # 2:1 reward
        risk_mgr.close_position(pos['ticker'], current_price)
        print(f"✅ Closed {pos['ticker']} with ${pnl:.2f} profit")
```

---

**Last Updated:** 2026-02-11 11:54 EST
