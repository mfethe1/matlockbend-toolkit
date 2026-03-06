# Trading Agent Team — Comparative Analysis
_Built by Lenny (QA/Guardian) | 2026-03-05_

---

## Architecture Overview

```
HERALD (macro/catalyst)  ──┐
SCOUT  (UW signals)      ──┼──► ORACLE (analysis) ──► SENTINEL (review) ──► APEX (execute)
ATLAS  (Schwab data)     ──┘          │                      │
                                      └──── LEDGER (P&L) ◄───┘
                                                  │
                                             REAPER (exits) ──► APEX
```

---

## Agent Comparison Table

| Agent    | Role                    | Data Sources                            | Output                  | Exec Power | Paper Safe |
|----------|-------------------------|-----------------------------------------|-------------------------|------------|------------|
| SCOUT    | Signal intelligence     | Unusual Whales (flow, dark pool, whale) | Ranked signal list      | ❌ None    | ✅ Yes     |
| ATLAS    | Market data fetch       | Schwab Market Data + Trader API (r/o)   | Account/chain snapshots | ❌ None    | ✅ Yes     |
| ORACLE   | Quant analysis          | SCOUT signals + ATLAS data + ORATS      | AnalysisReport          | ❌ None    | ✅ Yes     |
| SENTINEL | Pre-trade gatekeeper    | ORACLE reports + risk limits            | TradeTicket (APPROVED / REJECTED) | ❌ None | ✅ Yes |
| APEX     | Order execution         | TradeTicket (from SENTINEL only)        | Execution record        | ✅ Full    | ✅ Paper mode |
| HERALD*  | Macro/catalyst monitor  | Firecrawl + web_search + FRED           | Event risk flags        | ❌ None    | ✅ Yes     |
| LEDGER*  | P&L tracking            | Schwab closed orders (via ATLAS)        | Performance reports     | ❌ None    | ✅ Yes     |
| REAPER*  | Position management     | ATLAS live positions                    | Exit orders → APEX      | ✅ Via APEX | ✅ Paper  |

_* = Phase 2 agents (recommended, not yet built)_

---

## Key Differentiators Per Agent

### SCOUT vs others
- **Unique:** Only agent that reads Unusual Whales. Direct access to institutional options flow, dark pool, sweep detection, floor prints.
- **Does NOT do:** Any analysis, any scoring beyond heuristic conviction, any execution.
- **Why separate:** UW data is raw and noisy. Separation lets ORACLE apply rigorous filtering without polluting signal collection logic.

### ATLAS vs SCOUT
- **SCOUT** = external signal intelligence (what the market is *doing*)
- **ATLAS** = your account state (what *you* own and what the market *is* right now)
- **Key difference:** ATLAS is account-aware, SCOUT is market-aware. Both feed ORACLE but from different angles.
- **ATLAS is read-only by design** — it never touches the trader/orders endpoint. This is a safety hard wall.

### ORACLE vs SENTINEL
- **ORACLE** = quant engine. Maximizes alpha. Wants to trade. Optimistic by design.
- **SENTINEL** = risk engine. Minimizes loss. Conservative by design. Deliberately adversarial to ORACLE.
- **This tension is intentional.** ORACLE proposes, SENTINEL disposes. No trade executes without both agreeing.
- ORACLE checks: conviction score, structure selection, position sizing, entry/exit calculation.
- SENTINEL checks: account-level risk (daily loss limit, open position count), R/R ratio, ticket validity.

### APEX vs everyone else
- **The only agent with execution power.** Full stop.
- Hard-coded safety: will not execute without a SENTINEL-approved ticket. Cannot be bypassed in code.
- Paper mode is the default. `PAPER_TRADING=false` must be explicitly set to enable live trading.
- Every execution (paper or live) is logged to `paper_trading/paper_trades.jsonl`.

---

## Data Flow (Step by Step)

```
1. SCOUT.run_sweep()
   ↓ signals[] (ticker, direction, conviction, raw UW trade)

2. ORACLE.batch_analyze(signals)
   ↓ AnalysisReport[] (structure, entry, stop, target, position_size, regime)

3. SENTINEL.review(report) for each approved report
   ↓ TradeTicket (approved=True/False + rejection reasons)

4. APEX.execute(ticket) — paper only for now
   ↓ execution record logged to paper_trades.jsonl
```

---

## Risk Controls Summary

| Control                  | Enforced By | Value (default) |
|--------------------------|-------------|-----------------|
| Min conviction score     | SCOUT + ORACLE + SENTINEL | 0.45 (paper), 0.65 (live) |
| Max position size        | ORACLE (Kelly) + SENTINEL | $500 |
| Max daily loss           | SENTINEL    | $200 |
| Max open positions       | SENTINEL    | 5 |
| Min R/R ratio            | SENTINEL    | 1.5:1 |
| Paper trading lock       | APEX (hard) | True until PAPER_TRADING=false |
| Execution gate           | APEX (hard) | Requires SENTINEL approved ticket |

---

## What Each Agent Needs to Be Fully Operational

| Agent    | Blocking Dependency | Status |
|----------|--------------------|----|
| SCOUT    | UW API key         | ✅ Key present, live tested |
| ATLAS    | Schwab OAuth token | ⚠️ **Token expired — needs re-auth** |
| ORACLE   | ATLAS live prices + ORATS IV rank | ⚠️ Using placeholder prices until ATLAS online |
| SENTINEL | ORACLE reports     | ✅ Working (rejecting bad R/R correctly) |
| APEX     | SENTINEL tickets   | ✅ Paper mode working |

---

## Schwab Re-Auth Steps (Required for ATLAS + Live ORACLE)

1. Open this URL in browser (logged in as Michael):
   `https://api.schwabapi.com/v1/oauth/authorize?client_id=cNGEkf1XLRUnjxTNr7qmCJEnGJOUlLuPWtzkukqZdpohKqql&redirect_uri=https://127.0.0.1`
2. Authorize the app
3. Copy the redirected URL (will look like `https://127.0.0.1?code=XXXX&session=XXX`)
4. Run: `python3 atlas/agent.py --auth "<redirected_url>"`
5. Token saved to `trading/schwab_token.json` — good for 30 days

---

## Tomorrow's Paper Trading Plan

**09:25 AM ET** — SCOUT sweep runs (5 min before open)
**09:30 AM ET** — ORACLE + SENTINEL review cycle
**09:35 AM ET** — APEX paper executes approved trades
**12:00 PM ET** — Midday position check (via ATLAS when online)
**03:45 PM ET** — End-of-day paper P&L review
**04:15 PM ET** — Session summary posted to Telegram

All results logged to `paper_trading/` directory.
