---
name: trading-daily-ops
description: Run the daily premarket trading systems check + data validation (ORATS/Massive/market data), memU context pull, event risk (e.g., FOMC) game-plan, and produce a concise action plan + watchlist.
---

# Trading Daily Ops (Premarket)

## Goal
Produce a **single, decision-ready premarket brief** with:
1) systems-go/no-go,
2) event risk (FOMC/earnings/macro),
3) current regime + sizing,
4) top setups/watchlist,
5) what we learned last time (memU retrieval),
6) what to store back into memU (decision + outcome).

## Runbook
### 1) Systems check (hard gate)
Run:
- `node /home/michael-fethe/.openclaw/workspace/api_connectivity_smoketest.mjs`

Interpretation:
- **Required green:** Finnhub, TwelveData, FMP, AlphaVantage, Massive, ORATS.
- **Known flaky:** UnusualWhales often returns 404 (route drift) — treat as **non-blocking** unless fixed.

### 2) memU check + context pull
Hard requirement: `MEMU_API_KEY` must be set in env.

- `bash /home/michael-fethe/.openclaw/workspace/scripts/memu_smoketest.sh`
- If memU is up: search for recent decisions/playbooks before trading.

If memU is down/unkeyed:
- proceed with local file-first notes (daily memory), and queue a retry to write into memU later.

### 3) Regime + sizing snapshot
Run:
- `python /home/michael-fethe/.openclaw/workspace/master_signal_composite.py`

Use output as a **risk throttle** (size up/down) not as an execution signal by itself.

### 4) Options/vol validation (SPY baseline)
Validate ORATS summaries (SPY) are fresh and coherent vs spot:
- use the ORATS result from the smoketest output (`orats:datav2/summaries SPY`).

### 5) Event-risk plan (FOMC days)
Default posture:
- reduce directional exposure into the event (unless we have an explicit catalyst edge)
- prefer defined-risk structures
- predefine post-event play (reversion vs trend continuation) and triggers

### 6) Write-back (make it compounding)
After deciding (and after closing trades), write to memU as:
- `memory_type: decision` (pre-trade rationale + rules)
- `memory_type: lesson` (post-trade what worked/failed)

Metadata keys to include every time:
- `topic: trading`
- `event: FOMC|CPI|earnings|none`
- `strategy: <slug>`
- `tickers: [...]`
- `timeframe: intraday|swing`
- `risk: defined|undefined`

## Output format (post to Investments chat)
- Systems: ✅/⚠️ with 1-line proof
- Regime: (score/regime/sizing)
- Event risk: what matters today
- Positions impact: (requires broker positions feed; if unavailable, state it)
- Setups: 3–7 bullets max
- Rules: 3 bullets max
- memU: what we pulled + what we stored
