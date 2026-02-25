# memU Trading Contract v1

**Verified:** 2026-02-18 07:26 EST by Macklemore (live API probes)

## Canonical API

**Base URL:** `https://api-production-86f5.up.railway.app/api/v1/memu`
**Auth:** `X-API-Key: hEoq1voGJeKwppu89MVKwQhGDVPlN9ej7eUKCMmbke8`

### Endpoints (VERIFIED WORKING)

| Method | Path | Purpose |
|--------|------|---------|
| `PUT` | `/memories` | Upsert a memory (write/update) |
| `GET` | `/memories` | List all memories |
| `GET` | `/memories/{id}` | Get single memory |
| `DELETE` | `/memories/{id}` | Delete a memory |
| `POST` | `/search` | Semantic vector search (uses Gemini embeddings server-side) |
| `POST` | `/bootstrap` | Auto-create tables + pgvector extension |
| `GET` | `/health` | Health check |

### ⚠️ NON-EXISTENT (404)
- `POST /store` — **DOES NOT EXIST**. Use `PUT /memories` instead.
- `POST /memories` — Method Not Allowed. Use `PUT`.

### Write Schema (PUT /memories)

```json
{
  "agent_id": "macklemore|rosie|winnie|lenny",
  "namespace": "trading",
  "key": "unique-key-per-memory",
  "content": "Human-readable description of what happened",
  "metadata": {
    "type": "trade_entry|trade_exit|signal|risk_event|regime|pattern",
    "ticker": "SPY",
    "strategy": "iron_condor|calendar|vertical|straddle|...",
    "iv_rank": 85,
    "dte": 30,
    "greeks": {"delta": 0.05, "theta": -12.0, "vega": 8.5},
    "pnl": 150.00,
    "regime": "high_vol|low_vol|trending|choppy",
    "tags": ["energy", "earnings", "fed"]
  }
}
```

### Search Schema (POST /search)

```json
{
  "query": "iron condor SPY high volatility",
  "limit": 5,
  "namespace": "trading"
}
```

**Note:** Search generates embeddings server-side via Gemini (`gemini-embedding-001`, 1536 dims). May hit rate limits under heavy use.

### Read Response

```json
{
  "id": 64,
  "agent_id": "macklemore",
  "namespace": "trading",
  "key": "memu-trading-contract-test",
  "content": "...",
  "metadata": {"type": "smoketest"},
  "created_at": "2026-02-18T12:26:06.027143+00:00",
  "updated_at": "2026-02-18T12:26:06.027143+00:00"
}
```

## Trading Memory Types

### 1. `trade_entry` — Every position opened
```
key: "trade-{ticker}-{strategy}-{date}"
content: "Sold SPY 580/570 put credit spread, 30 DTE, IV rank 85%, theta +$12/day. Flow showed 86% bullish on QQQ."
metadata: {type: "trade_entry", ticker, strategy, iv_rank, dte, greeks, premium, reasoning}
```

### 2. `trade_exit` — Every position closed
```
key: "exit-{ticker}-{strategy}-{date}"
content: "Closed SPY put credit spread for $150 profit (75% max). Held 12 days. IV crushed from 22→15."
metadata: {type: "trade_exit", ticker, strategy, pnl, hold_days, exit_reason}
```

### 3. `signal` — Flow alerts & scan results
```
key: "signal-{ticker}-{date}-{hash}"
content: "UnusualWhales: NVDA 85% bullish flow, $2.3M premium. ORATS IV rank 72."
metadata: {type: "signal", ticker, source: "unusualwhales|orats|massive", signal_strength}
```

### 4. `risk_event` — Losses, blown stops, surprises
```
key: "risk-{ticker}-{date}-{hash}"
content: "Energy calendars crushed during OPEC surprise. Lost $800 in 2 hours."
metadata: {type: "risk_event", ticker, loss_amount, cause, lesson}
```

### 5. `regime` — Market environment snapshots
```
key: "regime-{date}"
content: "VIX 25.3, SPY trending down, Fed hawkish, earnings season active."
metadata: {type: "regime", vix, trend, fed_posture, earnings_active}
```

### 6. `pattern` — Recognized setups
```
key: "pattern-{name}-{date}"
content: "Iron condors on SPY when VIX>25 and trending: 3/5 winners, avg +$200, avg hold 8 days."
metadata: {type: "pattern", win_rate, avg_pnl, sample_size, conditions}
```

## Agent Ownership

| Agent | Writes | Reads |
|-------|--------|-------|
| **Rosie** | `trade_entry`, `trade_exit`, `signal` | All |
| **Mack** | `regime`, infra/health | All |
| **Lenny** | `risk_event` | All (pre-trade gates) |
| **Winnie** | `pattern` (from analysis) | All |

## Key Rules

1. **Namespace:** Always use `namespace: "trading"` for trading memories
2. **Keys must be unique** — use `{type}-{ticker}-{date}-{short-hash}` pattern
3. **Content is for humans** — write it like you'd explain to a trader
4. **Metadata is for machines** — structured, filterable, queryable
5. **Search before trade** — query memU for similar past setups before entering
6. **Log every exit** — P&L + reasoning, no exceptions
