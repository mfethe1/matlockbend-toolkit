# Trading Platform

Agent-supervised automated trading platform with options flow analysis and risk management.

## Components

### API Integrations
- **UnusualWhales** (`unusual_whales.py`): Options flow data, unusual activity tracking, sentiment signals
- **Massive.com** (`massive_api.py`): Market data, options chains, greeks, analytics (Options Advanced Plan)

### Risk Management
- **RiskManager** (`risk_manager.py`): Position validation, aggregate risk tracking, kill-switch enforcement

## Guardrails (Approved)

- **Max risk per position:** $500-$5,000
- **Aggregate open risk:** $15,000 max
- **Daily kill-switch:** -$2,000 (auto-closes all positions)
- **Max concurrent positions:** 5

## API Keys (Stored in TOOLS.md)

- UnusualWhales: `86bbd090-a255-48dd-b70d-1dce74280e5a`
- Massive.com: `uOtZLv0MxT_iRLpgAfZznnGipU5zdinO` (Options Advanced Plan)

## Installation

```bash
cd trading-platform
pip install -r requirements.txt
```

## Usage

### UnusualWhales - Get Unusual Options Flow
```python
from unusual_whales import UnusualWhalesAPI

uw = UnusualWhalesAPI("YOUR_API_KEY")
flows = uw.get_unusual_options_flow(limit=50, min_premium=100000)
sentiment = uw.get_sentiment_signal('AAPL')
```

### Massive.com - Get Market Data & Options
```python
from massive_api import MassiveAPI

massive = MassiveAPI("YOUR_API_KEY")
quote = massive.get_market_data('AAPL')
chain = massive.get_options_chain('AAPL')
iv = massive.get_implied_volatility('AAPL')
```

### Risk Management
```python
from risk_manager import RiskManager

rm = RiskManager()

# Validate new position
is_valid, reason = rm.validate_new_position('AAPL', 10, 150.0)

if is_valid:
    rm.add_position('AAPL', 10, 150.0, stop_loss=145.0)

# Update prices
rm.update_position_price('AAPL', 152.0)

# Check status
status = rm.get_status()

# Close position
pnl = rm.close_position('AAPL', 155.0)
```

## Development Status

- ✅ Phase 1: API Integration (UnusualWhales + Massive.com)
- ✅ Phase 2: Risk Management Framework
- ⏳ Phase 3: Agent Oversight System
- ⏳ Phase 4: Execution Framework

## Next Steps

1. Build trade signal generation engine
2. Implement automated execution with agent validation
3. Create monitoring dashboard
4. Add alert system for limit violations

---

Built by Macklemore (Agent B) - 2026-02-11
