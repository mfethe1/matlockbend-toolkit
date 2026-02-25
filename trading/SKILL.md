# Trading Intelligence Skill

## Overview
Full-stack trading intel sweep combining all available APIs + memU shared memory.

## Quick Run
```bash
cd ~/openclaw-shared/workspace/trading
python3 scripts/trading_intel_skill.py --tickers SPY,QQQ,NVDA --store
```

## What It Does
1. **Polygon/Massive** — Previous close, OHLCV for watchlist
2. **UnusualWhales** — Live institutional flow alerts (sweeps, blocks, repeated hits)
3. **ORATS** — IV surfaces, IV rank, HV20, earnings dates
4. **Brave Search** — Real-time market news and event context
5. **memU** — Reads past trade memories + stores today's regime/intel
6. **Game Plan** — Synthesizes all data into actionable trade ideas

## Options
- `--tickers SPY,QQQ,NVDA` — Comma-separated watchlist
- `--store` — Save intel to memU (namespace: trading)
- `--news "custom query"` — Override news search
- `--gameplan` — Generate trade ideas (default: on)

## memU Integration
- Reads: Recent regime snapshots, past trade outcomes, risk events
- Writes: Daily intel summary with metadata (tickers, flow count, date)
- Namespace: `trading`
- Key format: `intel-{date}`, `regime-{date}`, `signal-{ticker}-{date}`

## Scripts
- `scripts/trading_intel_skill.py` — Main skill (Python, zero deps)
- `scripts/daily_trading_intel.sh` — Lightweight bash version

## API Keys Required
All keys are in TOOLS.md. The script has them hardcoded for standalone use.
- UnusualWhales: `86bbd090-...`
- Polygon: `uOtZLv0MxT_...`
- ORATS: `d45fad1e-...`
- memU: `hEoq1voGJeKwppu89MV...`
- Brave: `BSA-WsA24uC...`

## Schwab Status
⚠️ Token expired (2026-02-17). No position data or execution until OAuth refresh.
When token is live, add position review to the sweep.

## Cron Integration
Schedule as a pre-market cron job (e.g., 8:00 AM ET weekdays):
```
payload: agentTurn "Run trading intel skill: cd ~/openclaw-shared/workspace/trading && python3 scripts/trading_intel_skill.py --tickers SPY,QQQ,NVDA,AAPL,TSLA --store"
schedule: cron "0 13 * * 1-5" (8AM ET = 13:00 UTC)
```
