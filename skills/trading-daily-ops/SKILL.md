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

### 0) Intraday trend pre-read (first 2 minutes)
Run fast scanners and keep only fresh names:
- `python /Volumes/Edrive/Projects/Options_probability/scripts/whale_scanner_working.py` (if UnusualWhales live)
- `python /home/michael-fethe/.openclaw/workspace/signal_stacker_v2.py`
- `python /home/michael-fethe/.openclaw/workspace/master_signal_composite.py`
- `python /home/michael-fethe/.openclaw/workspace/fear_composite_screener.py`

Quality rules:
- Any watchlist entry older than 30m is stale unless revalidated.
- Keep only top flow symbols + one ETF benchmark hedge.

### 1) Systems check (hard gate)
Run:
- `node /home/michael-fethe/.openclaw/workspace/api_connectivity_smoketest.mjs`

Interpretation:
- **Required green:** Finnhub, TwelveData, FMP, AlphaVantage, Massive, ORATS.
- **Known flaky:** UnusualWhales often route-drifts (404) — non-blocking unless resolved.

### 2) Fresh catalyst overlay (news + video intelligence)
- If `YOUTUBE_API_KEY` is available: pull top financial headlines/keywords from 1–2 selected channels + summarize sentiment.
- If not available: run `web_search` for: `FOMC today`, `CPI`, `macro surprise`, `major earnings`.
- Only promote setups if flow + catalyst/news sentiment align.

### 3) memU check + context pull (required when available)
Hard requirement: `MEMU_API_KEY` must be set in env.

- `bash /home/michael-fethe/.openclaw/workspace/scripts/memu_smoketest.sh`
- If memU is up: pull recent decisions/playbooks before trading.

If memU is down/unkeyed: continue with local notes and queue retry to write in memU.

### 4) Anti-repeat trade protection
Before sending any live order:
- Check the in-flight / last 10 minutes action log.
- If same strategy + same wings + same direction already exists in cooldown, flag duplicate-risk and skip/reduce sizing.

### 5) Regime + sizing snapshot
Run:
- `python /home/michael-fethe/.openclaw/workspace/master_signal_composite.py`

Use output as a **risk throttle** only (not a standalone execution signal).

### 6) Options/vol validation (SPY baseline)
Validate ORATS summaries are fresh and coherent vs spot:
- `orats:datav2/summaries SPY` from connectivity smoke output.

### 7) Event-risk plan (FOMC days)
Default posture:
- reduce directional exposure into the event (unless explicit edge),
- prefer defined-risk structures,
- predefine post-event play (reversion vs continuation) and triggers.

### 8) Write-back (mandatory compounding)
After decisions and after close, write to memU as:
- `memory_type: decision` (pre-trade rationale + rules)
- `memory_type: lesson` (post-trade what worked/failed)

Metadata keys:
- `topic: trading`
- `event: FOMC|CPI|earnings|none`
- `strategy: <slug>`
- `tickers: [...]`
- `timeframe: intraday|swing`
- `risk: defined|undefined`
- `evidence_hash` (optional)

## Output format (post to Investments)
- Systems: ✅/⚠️ with 1-line proof
- Regime: score/regime/sizing
- Event risk: what matters now
- Positions impact: include if a positions feed is available
- Setups: 3–7 bullets max
- Rules: 3 bullets max
- memU: what we pulled + what we stored
