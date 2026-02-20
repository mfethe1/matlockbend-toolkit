
## Iteration 11 — 2026-02-19 19:00 (Sentiment Signal Layer)

**Focus:** Formalizing the "Sentiment" layer with a robust, free data source (Crypto Fear & Greed Index) to act as a contrarian filter.

**Work Done:**
1.  **Implemented `fng_signal.py`:**
    -   Fetches live data from Alternative.me API.
    -   Normalizes 0-100 score to a -1.0 (Fear) to 1.0 (Greed) range.
    -   **Inverts the score** for the final trading signal: Extreme Fear (-0.86) produces a **+0.86 Bullish Signal** (Buy the fear).
    -   Status: ✅ Operational. Returns valid JSON signal.

2.  **Signal Logic:**
    -   Raw Value: 7 (Extreme Fear)
    -   Normalized FNG: -0.86
    -   **Trading Signal Score: +0.86 (Strong Buy)**

**Findings:**
-   The API is reliable and requires no key.
-   The current market state (Score 7) indicates "Extreme Fear," suggesting a high-probability mean-reversion buy opportunity if correlated with technical support.

**Next Steps:**
-   Integrate `fng_signal.py` into the `master_signal_composite.py` as the canonical `sentiment_score`.
-   Inspect CoinGecko Derivatives data to find reliable Open Interest sources.

## Iteration 12 — 2026-02-19 19:15 ET (Integration Pass)

### Shipped
- Integrated `fng_signal.py` into `master_signal_composite.py` as the **primary SENTIMENT input**.
  - Uses module output when available.
  - Falls back to direct `alt.me` API call if module import/runtime fails.
- Added `coingecko_derivatives_inspector.py` to evaluate CoinGecko derivatives exchange data quality and identify exchanges with non-empty `open_interest_btc`.

### Validation
- `python3 /home/michael-fethe/.openclaw/workspace/fng_signal.py` ✅
- `python3 /home/michael-fethe/.openclaw/workspace/coingecko_derivatives_inspector.py` ✅
- `python3 /home/michael-fethe/.openclaw/workspace/master_signal_composite.py` ✅

### Next
- Wire inspector output into a lightweight ranking cache for the derivatives layer.
- Add one regression test that ensures SENTIMENT stays available when `fng_signal` import fails (fallback path).

---

## Iteration 13 — CROSS-TOOL CORRELATION (2026-02-19 21:00 ET)
**Focus:** Build pairwise agreement matrix across all live signal layers to measure conviction and identify divergences.

### New Tool Discovery
- **Binance Futures API:** ❌ HTTP 451 (US geoblock). Cannot use for funding/OI from this runtime.
- **Bybit Public API:** ❌ HTTP 403 (likely similar restriction).
- **Kraken Public API:** ✅ Works. BTC/USD ticker + OHLC confirmed. US-friendly.
- **CoinGecko Derivatives:** ✅ Accessible but `open_interest_btc` field is sparse/null for many exchanges.
- **Alternative.me F&G:** ✅ Rock solid, no key, returns in <1s.
- **Stooq yield data:** ⚠️ OFFLINE at time of run (10Y/2Y CSV returned no usable data).

### Built: `cross_tool_correlation.py`
Collects simultaneous snapshots from 5 layers and computes:
- Pairwise sign-agreement (same direction = confirm, opposite = diverge)
- Agreement ratio and unanimity flag
- Net conviction score (average of all normalized layer scores)
- JSON output for downstream consumption

### Live Correlation Result (2026-02-19 21:00 ET)
| Layer | Score | Direction |
|---|---|---|
| FNG_CONTRARIAN | +0.860 | Bullish (Extreme Fear = Buy) |
| CG_MOMENTUM | +0.061 | Bullish (slight positive 24h) |
| DVOL_SIGNAL | +0.111 | Bullish (vol falling) |
| PRICE_TREND | +0.146 | Bullish (BTC up vs prior day) |
| YIELD_CURVE | OFFLINE | — |

**Result: 100% UNANIMOUS BULLISH** across 4/4 active layers.
- Agreement: 6/6 pairs (100%)
- Avg conviction: +0.2945
- Key insight: FNG contrarian (+0.86) is the strongest signal by far; the other 3 layers weakly confirm. This is a **high-fear, low-momentum** setup — classic "buy the dip" candidate but with weak follow-through so far.

### Interpretation
- Conviction is moderate (+0.29), not extreme. The unanimity is driven by FNG's outsized contrarian score.
- If PRICE_TREND and CG_MOMENTUM were to flip negative (price drops further), we'd see **divergence** — FNG saying "buy fear" while price says "don't catch the knife." That's when the correlation matrix becomes most valuable.
- The YIELD_CURVE layer being offline is a gap; Stooq's CSV endpoint was unreliable at this hour.

### Next
1. Add snapshot persistence (append JSON to `correlation_history.jsonl`) to enable rolling correlation over time.
2. Fix YIELD_CURVE fallback (try FRED API direct or AlphaVantage Treasury yields).
3. Rotate next to **Strategy Synthesis**: convert this unanimous-but-moderate signal into a concrete position sizing recommendation.
