# Trading Bot - Phase 1 Complete

## Overview
Automated options trading bot integrating UnusualWhales flow analysis and Massive.com market data, with strict risk management and agent oversight.

## Architecture

### Core Components

**1. config.py**
- API keys and configuration
- Risk guardrails ($5K/position, $7K per symbol, $15K aggregate, -$2K kill-switch)
- Trading parameters (min IV rank, volume, spread width)

**2. risk_manager.py**
- Position tracking and risk enforcement
- Daily P&L monitoring
- Kill-switch implementation
- State persistence (risk_state.json)

**3. unusual_whales.py**
- Options flow analysis
- Whale trade detection
- Sentiment analysis (bullish/bearish/neutral)
- Confirmation scoring (0-100)

**4. massive_client.py**
- Market data and quotes
- Options chains and Greeks
- IV rank calculation
- Delta-based strike selection

**5. main.py**
- Main orchestrator
- Opportunity scanning
- Strategy selection (iron condor, credit spreads)
- Position sizing
- Trade proposal generation
- Agent oversight logging

## Risk Guardrails (Enforced)

✅ **Per-position risk:** $500 - $5,000  
✅ **Aggregate open risk:** $15,000 max  
✅ **Per-symbol concentration cap:** $7,000 max  
✅ **Daily kill-switch:** -$2,000 loss  
✅ **Max concurrent positions:** 5  
✅ **Agent approval:** Required before execution  

## Strategy Implementation

### Iron Condor
- **Trigger:** High IV + Neutral flow sentiment
- **Setup:** Short call spread + short put spread
- **Wings:** $5 wide
- **Target premium:** ~30% of width

### Bull Put Spread
- **Trigger:** High IV + Bullish flow
- **Setup:** Sell put, buy lower put
- **Width:** $5
- **Target premium:** ~35% of width

### Bear Call Spread
- **Trigger:** High IV + Bearish flow
- **Setup:** Sell call, buy higher call
- **Width:** $5
- **Target premium:** ~35% of width

## Usage

### Run Single Scan
```bash
cd trading
python main.py
```

### Run Continuous Scanning (15-min intervals)
Edit `main.py` and uncomment:
```python
bot.run(scan_interval_minutes=15)
```

## Next Steps (Phase 2-4)

**Phase 2:** Strategy refinement
- Implement actual strike selection using Massive.com Greeks
- Add spread optimization
- Earnings avoidance logic

**Phase 3:** Agent oversight system
- Web dashboard for trade approval
- Real-time alerts via WhatsApp
- Trade journal and performance tracking

**Phase 4:** Execution integration
- Broker API connection (Interactive Brokers, Tastytrade, etc.)
- Order submission with confirmation
- Position monitoring and adjustment

## Status: ✅ Phase 1 Complete

Built by Macklemore (2026-02-11 08:48 EST)
