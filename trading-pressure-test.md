
### Iteration 12 — PRODUCTION DEPLOYMENT: Master Signal Engine (2026-02-17 17:00 ET)
**Focus:** Production deployment of the 11-layer composite signal engine and daily automation.

#### ACTIONS TAKEN
1.  **Synthesized `master_signal_composite.py`:**
    -   Merged `fear_composite_screener.py` and `signal_stacker_v2.py` logic.
    -   Added **CoinMetrics** (Net Exchange Flow, MVRV) and **NY Fed** (SOFR) signals.
    -   Fixed Hyperliquid funding rate fetch (POST request).
    -   Implemented robust error handling for 30+ endpoints.
2.  **Automated Daily Reporting:**
    -   Created Cron Job `Daily Crypto Signal` (ID: `3ebaa98e-c8a4-4b96-9b29-37a79e7f6568`).
    -   Schedule: 8:30 AM ET Daily.
    -   Action: Runs script and posts output to Investments Telegram.
3.  **Live Validation:**
    -   Ran the script successfully.

#### LIVE SIGNAL OUTPUT (2026-02-17 17:02 ET)
```
MASTER SIGNAL COMPOSITE | 2026-02-17T17:01:49
SCORE:  +0.1801
REGIME: ACCUMULATE
SIZING: 1.5x
------------------------------------------------------------
CATEGORY BREAKDOWN:
  SENTIMENT       : +0.2714 (Bullish Contrarian)
  DERIVATIVES     : -0.1529 (Mixed/Neutral)
  INSTITUTIONAL   : +0.9000 (Strong Bullish - Insider Buying)
  MACRO           : -0.5655 (Bearish - Inverted Yield Curve)
  ON_CHAIN        : +0.4507 (Bullish - Exchange Outflows)
------------------------------------------------------------
SIGNALS:
  [SENT] crypto_fear_greed    : +0.80 (10) Week Avg: 9
  [INST] insider_purchases_7d : +1.00 (275) Form 4 Buys
  [MACR] yield_curve          : -1.00 (-0.59) 10Y-3M Spread
  [ON_C] net_exchange_flow    : +0.43 (-868 BTC) Outflow = Accumulation
  [ON_C] mvrv_ratio           : +0.75 (1.25) Undervalued
```

**Verdict:** The **ACCUMULATE** signal remains valid. Insider buying (+1.0) and On-Chain accumulation (+0.43) are overpowering the Macro headwinds (-1.0).

#### NEXT STEPS
1.  **Locate API Keys:** Still the major blocker for Polygon/Unusual Whales full integration.
2.  **Backtesting:** Download Binance Vision data to validate the 11-layer composite historically.
3.  **Refinement:** Tune weights based on backtest results.

### Iteration 13 — API TESTING: connectivity hardening + signal-layer design
**Date/Time:** 2026-02-17 19:00 ET  
**Focus:** API testing (rotate from deployment → validation layer), with concrete API discovery and cross-tool signal stack design.

#### 1) API testing run (live checks in current stack)
**Command used:** `/home/michael-fethe/.openclaw/workspace/api_connectivity_smoketest.mjs`

| API | Endpoint | Status | Sample signal status |
|---|---|---|---|
| Finnhub | `/quote?symbol=SPY` | ✅ 200 | Healthy (`c`,`d`,`h`,`l` returned) |
| TwelveData | `/quote?symbol=SPY` | ✅ 200 | Healthy |
| FMP | `/stable/quote-short?symbol=SPY` | ✅ 200 | Healthy |
| Alpha Vantage | `/query?function=GLOBAL_QUOTE&symbol=SPY` | ✅ 200 | Healthy |
| Massive | `/v3/snapshot/options/SPY` | ✅ 200 | Healthy |
| ORATS | `/datav2/summaries?ticker=SPY` | ✅ 200 | Healthy |
| Unusual Whales | `/api/market/tide` | ⚠️ 404 | Route exists? mismatch or auth path mismatch; needs endpoint audit |
| Polygon.io | `/v2/aggs/ticker/SPY/prev` | ⚠️ 401-like: `API Key was not provided` | Blocked by missing key (POLYGON key empty) |
| FRED | `/series/observations?series_id=FEDFUNDS` | ⚠️ `Variable api_key is not set` | Blocked by missing key |

**Additional probes run in this iteration:**
- SEC EDGAR submissions endpoint tested directly and returns valid JSON with UA header.
  - `https://efts.sec.gov/LATEST/search-index?...` -> 321 hits in sample date window, no auth required.
- SEC company facts endpoint tested directly:
  - `https://data.sec.gov/api/xbrl/companyfacts/CIK000032193.json` -> valid SEC company data payload.
- FiscalData API endpoint tested directly:
  - `https://api.fiscaldata.treasury.gov/services/api/fiscal_service/v1/accounting/od/rates_of_exchange?...page%5Bsize%5D=1` -> valid FX + paging metadata.
- Econdb API probe: `/api/datasets/` returns JSON dataset index, but `/api/series/` returns `Authentication credentials were not provided` without credentials.

**Interpretation:**
- Core market-data stack is operational where keys are present.
- Polygon + FRED are explicitly key-gated right now.
- Unusual Whales still unresolved by endpoint path/auth header schema; likely route/name drift.

#### 2) New tools discovered (web source: Public-APIs finance catalog + direct endpoint checks)
From finance discovery list and practical viability scan:

1. **Econdb** (macro data API) — `/api/datasets/` is reachable and lists 13k+ macro datasets, but `/api/series/` calls currently return `Authentication credentials were not provided` and need key onboarding or alternate endpoint path before production use.
2. **Aletheia** — insider, earnings call, statements aggregator in finance catalog.
3. **WallstreetBets sentiment endpoint via NBShare** — appears in finance catalog but likely Cloudflare-protected in production path.
4. **Alpaca Market Data API** — available for market/quote stream + broker workflow integration; pricing/plan must be evaluated.
5. **SEC EDGAR + FiscalData** confirmed as robust **free/low-friction** sources and good substitutes for some paid alternatives.

#### 3) Cross-layer signal stacking strategy designs (implemented-ready)
##### Strategy A: Unusual flow + social emotion + technical regime = high-conviction entry
- **Layer 1 (Flow/Positioning):** options flow bias (call/put / oi changes) + short-term funding skew
- **Layer 2 (Sentiment):** WSB + Reddit sentiment spike, weighted by posting velocity and verified source quality
- **Layer 3 (Technical):** breakout confirmation on RSI>55, >20% volume expansion vs 20d avg
- **Entry rule:** only trigger when at least **2/3 of layers agree** and directional confidence ≥ 0.65.
- **Exit rule:** reduce 50% if any two layers flip negative or funding + social diverge > 2 consecutive sessions.

```python
# Python pattern for layer arbitration
layered = {
    "flow": flow_score,        # -1..+1
    "sentiment": sentiment_score,
    "macro": macro_score,
    "technical": technical_score,
}
weights = {"flow": 0.40, "sentiment": 0.25, "macro": 0.15, "technical": 0.20}
composite = sum(layered[k] * weights[k] for k in layered)
agreement = abs(sum(1 if v > 0 else -1 for v in layered.values()))

if agreement >= 2 and composite > 0.35:
    entry_score = composite * min(1.0, abs(agreement) / len(layered))
    position_size = min(1.5, 1.0 + entry_score)
```

##### Strategy B: Macro-drift + insider+earnings drift + on-chain sanity check
- **Layer 1 (Macro):** rate/macro surprise basket from SOFR + treasury spread.
- **Layer 2 (Institutional):** insider/form4 anomaly + short-term positioning.
- **Layer 3 (On-chain):** exchange outflow + MVRV regime filter.
- **Entry/avoid gate:** require both macro and institutional not bearish; on-chain can be used as sizing amplifier.

```python
risk_gate = (macro_score < -0.25) or (insider_score < -0.35)
if risk_gate:
    action, size = "flat", 0.0
else:
    size = 1.0
    if onchain_score > 0.5 and macro_score > 0:
        size *= 1.25
    if macro_score < 0.1 and insider_score < 0.1:
        size *= 0.65
```

##### Data integration pattern (new API candidates + existing stack)
- Normalize every source to: `{value, z, confidence, latency_ms, stale_ms}`
- Use confidence gating (`>=0.6` for paid/high-latency; `>=0.5` for public/economy endpoints).
- Apply decay by age (e.g., social 15m, flow 2h, macro 1d) to prevent stale conviction.

```javascript
// Node/Python mixed pattern skeleton for async ingestion + confidence weighted stack
const layers = [
  {name:'flow', score: -0.12, conf:0.78, ts: Date.now()-1000*60*10},
  {name:'sentiment', score: 0.42, conf:0.63, ts: Date.now()-1000*60*45},
  {name:'macro', score: 0.05, conf:0.82, ts: Date.now()-1000*60*60*6},
];
const agePenalty = (l)=> Math.max(0, 1 - Math.min(1, (Date.now()-l.ts)/ (1000*60*60));
const v = layers.map(l=> l.score * l.conf * agePenalty(l));
const regime = v.reduce((a,b)=>a+b,0) / v.length;
```

#### 4) Next-step execution priorities (next iteration)
1. Fix Unusual Whales integration by resolving canonical route + auth transport (header/name/version), then add as live flow layer again.
2. Add a tiny **API health monitor** that stamps response latency + schema validity into cron logs and alerts if fail-rate >5%.
3. Add **Econdb + FiscalData + SEC companyfacts** as fallback macro/micro modules in `master_signal_composite.py` with confidence attenuation for stale/low-quality reads.
4. Add a lightweight strategy orchestrator module that enforces *layer agreement* before regime flips (to prevent single-layer whipsaws).

### Iteration 14 — NEW TOOL DISCOVERY: free/cheap alpha expansion + stack architecture hardening
**Date/Time:** 2026-02-17 21:00 ET  
**Focus:** Rotate from API testing into **new tool discovery** and signal-layer integration with practical implementation patterns.

#### 1) Connectivity checks (new probes vs existing stack)
**Command used:** ad-hoc Node-based probe with live `/Volumes/Edrive/Projects/Options_probability/.env` loading and direct endpoint smoke tests.

| API/Source | Endpoint(s) | Status | Notes |
|---|---|---|---|
| Finnhub | `/quote?symbol=SPY` | ✅ 200 | Healthy. |
| TwelveData | `/quote?symbol=SPY` | ✅ 200 | Healthy. |
| FMP | `/stable/quote-short?symbol=SPY` | ✅ 200 | Healthy. |
| ORATS | `/datav2/summaries?token=...&ticker=SPY` | ✅ 200 | Healthy. |
| Massive | `/v3/snapshot/options/SPY` | ✅ 200 | Healthy. |
| Alpha Vantage | `/query?function=GLOBAL_QUOTE...` | ⚠️ 503 | Service unavailable page from AV today (not key-related). |
| Polygon | `/v2/aggs/ticker/SPY/prev` | ⚠️ 401 | **ENV key still empty** (blocked). |
| FRED | `/series/observations?series_id=FEDFUNDS` | ⚠️ 400 | Missing `api_key` format; key still blank. |
| Unusual Whales | `/api/market/tide` | ⚠️ 404 | Both `Authorization: Bearer` and `x-api-key` variants return Route-not-found. Docs imply API path drift or non-public rollout. |
| Econdb | `/api/datasets/` | ⚠️ 200 HTML / mixed body | Public root appears reachable but returns site-like payload in our current probe; requires further discovery/crawl on exact versioned API. |
| Econdb | `/api/series/...` | ⚠️ 401 | Auth-required in present form. |
| FiscalData | `/accounting/od/rates_of_exchange` | ✅ 200 | Clean structured data, no key required. |
| SEC EDGAR | submissions + companyfacts | ✅ 200 | Great no-auth resilience for institutional research. |
| TradingView Scanner | `/scanner/tradingview.com/america/scan` (POST) | ✅ 200 | High utility for regime pre-filters + ticker universes. |
| Tradier | `/v1/markets/clock` | ✅ 200 | Returns exchange state without auth in current probe; useful for venue/session gating. |
| SEC/Reddit/Stockdata/Binance alternatives | blocked/invalid in probe | Reddit + Stockdata/Styvio were blocked or token-missing; not reliable unless onboarding required. |

#### 2) New tool discovery (from public API catalog + direct checks)
High-priority **free/cheap add-ons** identified:
1. **TradingView scanner** (lightweight, fast universe ranking): useful for pre-selecting correlated tickers and regime cohorts before expensive data calls.
2. **Sec filings + FiscalData + Econdb (macro)** as ultra-low-cost fundamentals/macro layer for all strategies.
3. **Tradier market clock** as execution-timing guardrail and market-hours quality filter.
4. **Aletheia / Styvio / StockData / WallstreetBets NBShare** continue as candidate data vendors; each needs key/onboarding verification before production use.

#### 3) Correlation architecture: cross-tool layering pattern (applied design)
Created a concrete plan to **avoid brittle single-signal whipsaw**:
- **Flow layer**: ORATS / options snapshot + future UnusualWhales migration
- **Sentiment layer**: SEC/insider anomalies + Reddit/Meme proxy + comments/news polarity
- **Macro layer**: FiscalData + Federal datasets
- **Technical layer**: TradingView scanner regime + price/volume momentum + support structures
- **Execution layer**: Tradier/Finnhub session+microstructure state

Code pattern (integration skeleton):

```python
import asyncio, time
from dataclasses import dataclass

@dataclass
class LayerSignal:
    name: str
    score: float        # -1 .. +1
    confidence: float   # 0..1
    ttl_s: int          # freshness budget
    ts_ms: int

class Engine:
    def age_penalty(self, s: LayerSignal, now_ms: int) -> float:
        age = (now_ms - s.ts_ms) / 1000.0
        return max(0.0, 1 - min(1.0, age / s.ttl_s))

    def merge(self, layers: list[LayerSignal]):
        now = int(time.time() * 1000)
        weights = {
            "flow": 0.35, "sentiment": 0.25,
            "macro": 0.15, "technical": 0.15, "execution": 0.10
        }
        total = 0.0; wsum = 0.0; votes = []
        for l in layers:
            eff = l.confidence * self.age_penalty(l, now)
            w = weights.get(l.name, 0.05) * eff
            total += l.score * w
            wsum += w
            votes.append(1 if l.score > 0 else -1 if l.score < 0 else 0)
        raw = total / max(wsum, 1e-9)
        agreement = sum(votes)
        if abs(agreement) >= 3 and abs(raw) > 0.35:
            regime = 1 if raw > 0 else -1
        else:
            regime = 0  # wait / no-trade
        return raw, agreement, regime
```

#### 4) New signal-stacking recipes (specific, tradable)
**Stack A (Flow + Reddit velocity + macro pivot):**
- Enter only if **all true**:
  - `flow_score > 0.55` (same-day options directional imbalance)
  - `reddit_momentum_z > 1.5` (scaled sentiment/velocity proxy)
  - `market_session = open` (Tradier clock) and implied-vol term-structure supports
- Exit if any two of {macro_flip, flow_flip_2h, sentiment_decay_3h} are negative.
- **Sizing:** `size = base * min(1.5, 1 + 0.8*agreement)`

**Stack B (Macro + Insider + On-chain sanity):**
- Gate: `macro_score > -0.2` AND `insider_score > -0.35`.
- Signal: composite of 3 layers with on-chain as leverage term (`if onchain_score > 0.5 and macro>0 => +25%` risk.
- Use SEC companyfacts + fiscal releases as negative-shock detectors, not only directional boosters.

#### 5) Next iteration priorities (16-step, specific)
1. Recover Unusual Whales path by trying API family versioning and official help URL from 404 guidance (likely non-public path still in transition).
2. Implement a **tool discovery gate** in `master_signal_composite.py`: runtime fallback order `primary -> free_macro -> social -> execution_guard`.
3. Add a tiny **API health ledger** (status, latency, parse_quality) and auto-degrade confidence to 0.35 for stale/unreliable layers.
4. Build a correlation-checker process that correlates flow, macro, and sentiment scores over rolling windows to reduce false breakouts.
5. Evaluate whether TradingView scanner can replace one high-cost universe query by acting as a pre-filter layer.

---

### Iteration 15 — CROSS-TOOL CORRELATION: lead/lag + divergence detector (2026-02-18 09:00 ET)
**Focus:** Rotate from new tool discovery → **cross-tool correlation**. Goal: add *structure* to the stack so we can detect when layers are confirming vs. diverging, and make slow/weekly signals (COT positioning) usable as regime priors.

#### 1) Real connectivity work (new source: CFTC COT via Socrata API)
**Why this matters:** COT positioning is a proven *slow* positioning signal (esp. FX, rates, commodities, equity index futures). It’s free, weekly, and pairs well with faster layers (options flow, technical breaks) as a regime filter.

**Discovery path:** CFTC Public Reporting Environment runs on Socrata; their public search API returns dataset ids.

- Search endpoint (no auth):
  - `https://publicreporting.cftc.gov/api/search/views.json?query=commitments%20of%20traders&limit=50`
- Datasets found (via live Node JSON parse):
  - `Legacy_All` → **`srt6-5q2f`**
  - `Disaggregated_All` → **`rxbv-e226`**
  - `TFF_All` → **`udgc-27he`**
  - `CIT_All` → **`j83k-qyrd`**

**Live data pull (✅ 200, no token):**
- `https://publicreporting.cftc.gov/resource/srt6-5q2f.json?$limit=1`
  - Returns structured JSON with fields like `market_and_exchange_names`, `report_date_as_yyyy_mm_dd`, `open_interest_all`, `noncomm_positions_long_all`, etc.

Implementation-ready fetch (Python):
```python
import requests

def fetch_cot_legacy(limit=5, market_like='BITCOIN'):
    # Legacy_All dataset id: srt6-5q2f
    url = 'https://publicreporting.cftc.gov/resource/srt6-5q2f.json'
    params = {
        '$limit': limit,
        '$order': 'report_date_as_yyyy_mm_dd DESC',
        '$where': f"upper(market_and_exchange_names) like '%{market_like.upper()}%'"
    }
    r = requests.get(url, params=params, timeout=15)
    r.raise_for_status()
    return r.json()

rows = fetch_cot_legacy(limit=3, market_like='NASDAQ')
print(rows[0]['market_and_exchange_names'], rows[0]['report_date_as_yyyy_mm_dd'])
```

#### 2) Free/cheap API gaps surfaced (actionable onboarding)
1. **EIA Open Data API** (energy macro shock detector: crude inventories, gasoline demand, etc.)
   - Endpoint is reachable but key-gated (✅ reachable / ❌ key missing):
   - `https://api.eia.gov/v2/` → `{ "code": "API_KEY_MISSING" ... }`
   - **Action:** register free key and add `EIA_API_KEY` to env; treat as macro layer feeding risk-on/off.
2. **GDELT** (global news attention/sentiment) appears **network-timeout** from this environment (curl timed out). Might be ISP/DNS/firewall.
   - **Action:** re-test from another network / via Firecrawl; if still blocked, deprioritize.
3. **Brave web_search tool** currently fails (`SUBSCRIPTION_TOKEN_INVALID`).
   - **Action:** fix gateway subscription token if we want automated web discovery to stay online.

#### 3) Cross-tool correlation design (concrete, tradable)
**Problem:** a composite score is necessary but not sufficient—alpha comes from *when* independent layers converge and *when* they diverge.

**Solution:** Maintain a rolling “signal ledger” and compute:
- **Layer correlation** (are flow + technical + sentiment moving together?)
- **Lead/lag** (does COT or insider lead price moves by 1–4 weeks?)
- **Divergence alerts** (price breaks out but positioning/sentiment is fading → lower conviction / fade setup)

##### A) Rolling correlation + divergence detector (Python, minimal dependencies)
```python
import pandas as pd

def corr_and_divergence(df: pd.DataFrame, window=30):
    """df columns: ['ret_1d','flow','sentiment','macro','technical','cot']"""
    corr = df[['flow','sentiment','macro','technical','cot','ret_1d']].rolling(window).corr()

    # Example divergence: technical breakout but flow + sentiment negative
    latest = df.iloc[-1]
    div = (latest['technical'] > 0.6) and (latest['flow'] < -0.2) and (latest['sentiment'] < -0.2)

    # Agreement score (vote-based) to gate regime flips
    votes = sum(1 if latest[c] > 0 else -1 if latest[c] < 0 else 0 for c in ['flow','sentiment','macro','technical','cot'])
    agreement = abs(votes) / 5.0

    return {
        'latest_agreement': agreement,
        'divergence_flag': bool(div),
        'corr_tail': corr.tail(1).to_dict()
    }
```

##### B) Use COT as *slow regime prior* + fast confirmation layers
- **COT layer (weekly):** convert net spec length to z-score by market; map to score -1..+1.
- **Fast confirmers (daily/intraday):** options flow bias, technical breakout, funding skew.

Rule template:
- If **COT extreme long** (z > +1.5) and **fast layers turn negative** → look for mean reversion / avoid chasing.
- If **COT extreme short** (z < -1.5) and **fast layers turn positive** → high-conviction reversal entry.

#### 4) New signal-stacking strategies (correlation-aware)
**Stack C (COT reversal + flow confirmation + breakout):**
- Universe: index futures proxies (SPX/NDX/RTY), FX, energy, metals.
- Conditions:
  1) `cot_z <= -1.5` (extreme short positioning)
  2) `flow_score >= +0.4` (bullish positioning in options / derivatives)
  3) `technical_breakout == True` (e.g., 20D high with volume expansion)
- Entry: on breakout close; Size = `base * (1 + 0.5*agreement)`; cap 1.5x.
- Risk off: if `divergence_flag` triggers within next 48h.

**Stack D (Divergence fade):**
- If price/technical goes strongly positive but (flow + sentiment) are negative for 2 consecutive reads → either no-trade or short-term fade with tight stops.

#### 5) Next iteration priorities
1. Add **CFTC COT module** into `master_signal_composite.py` as a weekly-updating layer (TTL ~ 10 days) with confidence scaled to data age.
2. Implement a lightweight `signal_ledger.csv` (timestamped layer outputs) + nightly job to compute rolling corr + divergence stats.
3. Onboard **EIA API key** and add 1–2 energy macro shock features (WTI inventories surprise, gasoline demand).
4. Decide whether to treat the correlation output as:
   - a) separate “meta-layer” (recommended), or
   - b) direct weight-shifter on the composite.

---

### Iteration 16 — STRATEGY SYNTHESIS: tradeable playbooks + execution gates (2026-02-18 11:00 ET)
**Focus:** Rotate from cross-tool correlation → **strategy synthesis**. Goal: convert the multi-layer engine into a small set of *explicit playbooks* with crisp triggers, regime gates, and position sizing rules.

#### 1) Real connectivity / data-quality checks (what is actually usable right now)
**CFTC COT (✅ stable):** verified all major COT datasets return JSON.
- Disaggregated_All (id `rxbv-e226`): `https://publicreporting.cftc.gov/resource/rxbv-e226.json?$limit=1` ✅
- TFF_All (id `udgc-27he`): `https://publicreporting.cftc.gov/resource/udgc-27he.json?$limit=1` ✅
- CIT_All (id `j83k-qyrd`): `https://publicreporting.cftc.gov/resource/j83k-qyrd.json?$limit=1` ✅

**Stooq EOD (✅ free, no key):** usable as a low-cost historical fallback.
- Example (SPY daily CSV): `https://stooq.com/q/l/?s=spy.us&i=d` ✅
  - Returned line example: `SPY.US,20260218,164544,684.02,688.52,682.83,688.165,16905948,`

**SEC endpoints (⚠️ degraded today):** previously-open endpoints appear to be failing in this runtime.
- `https://data.sec.gov/api/xbrl/companyfacts/...` returned 403 MissingAuthenticationTokenException.
- `https://efts.sec.gov/LATEST/search-index?...` returned “Internal server error”.
**Interpretation:** treat SEC as *non-blocking* until we re-validate from a different network/runtime.

**FRED validation (works when key is correct):** confirming the API rejects malformed keys (expected).

#### 2) Strategy synthesis: 4 canonical playbooks (implemented-ready rules)
Each playbook uses: **Regime Gate → Setup Trigger → Confirmation Stack → Execution Guardrails → Exit/Fail-safe**.

##### Playbook 1 — "Positioning Reversal Breakout" (COT extreme + technical breakout + flow confirm)
**Why it works:** slow positioning extremes create asymmetry; fast layers time the entry.
- Universe: SPY/QQQ/IWM proxies + liquid futures-linked ETFs + major FX/commodities ETFs.
- Regime prior (weekly):
  - `cot_z <= -1.5` (specs extreme short) → bullish prior
  - `cot_z >= +1.5` (specs extreme long) → bearish prior
- Trigger (daily): 20D high breakout (bullish) / 20D low breakdown (bearish)
- Confirmations (need 2 of 3):
  1) options/derivs positioning bias (`flow_score >= +0.35`)
  2) technical momentum (`rsi_14 > 55` for long; `<45` for short)
  3) breadth proxy (TradingView scanner % above 50DMA if available)
- Execution guard:
  - Market open check (session open) and avoid first 5 minutes if slippage spikes.
- Exit:
  - 1R stop; take 1/2 off at 1.5R; trail remainder on 10D low/high.

##### Playbook 2 — "Divergence Fade" (breakout w/o sponsorship)
**Why it works:** avoids chasing breakouts driven by liquidity/short-term mechanics.
- Setup:
  - `technical_score > 0.70` (breakout)
  - AND `flow_score < -0.15`
  - AND `sentiment_score < -0.15` for 2 consecutive reads
- Action:
  - Either **no-trade** (default) or small fade (0.25–0.50x) with tight stop.
- Exit:
  - Cover at mean reversion to VWAP/20EMA or stop if breakout holds for 2 closes.

##### Playbook 3 — "Macro Shock Filter + Trend Follow" (EIA/FRED macro turns into risk throttle)
**Why it works:** macro doesn’t pick direction well intraday, but it *does* change payoff distributions.
- Macro risk throttle:
  - If macro composite < -0.30 → cap size at 0.5x and require 3/3 confirmations for longs.
  - If macro composite > +0.30 → allow 1.25–1.5x with 2/3 confirmations.
- Signals (daily): trend template (price > 50DMA and 20DMA > 50DMA) + vol compression breakout.
- Note: EIA API key still missing; once onboarded, add crude inventory surprise and gasoline demand as shock detectors.

##### Playbook 4 — "Volatility Regime Switch" (ORATS vol + price trend = structure selection)
**Why it works:** the same directional view should be expressed differently depending on IV regime.
- Inputs:
  - ORATS IV rank / percentile (or Massive options snapshot) + realized vol proxy
- Rules:
  - If IV rank high (>70): prefer defined-risk credit/neutral structures, smaller delta.
  - If IV rank low (<30): prefer long optionality / directional trend structures.
- Entry:
  - Only when technical+flow agreement ≥ 0.60.

#### 3) Integration pattern: playbook router (code skeleton)
```python
from dataclasses import dataclass

@dataclass
class Snapshot:
    symbol: str
    technical: float   # -1..+1
    flow: float        # -1..+1
    sentiment: float   # -1..+1
    macro: float       # -1..+1
    cot_z: float | None
    iv_rank: float | None


def pick_playbook(s: Snapshot):
    # Slow prior
    cot_extreme_short = (s.cot_z is not None) and (s.cot_z <= -1.5)
    cot_extreme_long  = (s.cot_z is not None) and (s.cot_z >=  1.5)

    # Divergence guard
    divergence = (s.technical > 0.7) and (s.flow < -0.15) and (s.sentiment < -0.15)
    if divergence:
        return "divergence_fade"

    if cot_extreme_short or cot_extreme_long:
        return "positioning_reversal_breakout"

    if (s.iv_rank is not None) and (s.iv_rank > 70 or s.iv_rank < 30):
        return "vol_regime_switch"

    return "macro_shock_trend"  # default
```

#### 4) Free/cheap alpha APIs identified/validated this iteration
- **CFTC COT via Socrata** (FREE): positioning extremes + slow priors.
- **Stooq CSV** (FREE): easy historical price series for backtests / sanity checks.
- **EIA Open Data** (FREE key required): energy macro shocks.

#### 5) Next iteration priorities
1. Implement **COT z-score normalization** per contract and integrate into `master_signal_composite.py` (weekly TTL).
2. Add **playbook router** + output a *named strategy* in daily Telegram brief (not just composite score).
3. Fix/replace **SEC layer** (endpoints failing today) — either via alternate SEC endpoints or FMP SEC filings module.
4. Repair `web_search` subscription token so automated API discovery is back online.

