"""
ORATS (Options Research & Technology Services) API Client
Delayed Data API: summaries, cores, IV rank, implied monies (vol surface), forecast monies.
15-min delayed, augmented with hundreds of proprietary indicators.

Docs: https://orats.com/docs/delayed-data-api
Auth: query param ?token=<api_key>
Rate limit: 100 req/min, 5000 rows max per response

NOTE: We have access to delayed endpoints only (not live/strikes).
The delayed data is extremely rich — vol surfaces, IV rank, earnings effects,
historical vol, skew, term structure, and 200+ proprietary indicators.
"""

import os
import logging
from typing import Dict, List, Optional, Tuple
from dataclasses import dataclass, field

try:
    from .utils.http import (
        SimpleRateLimiter,
        RateLimitConfig,
        build_retrying_session,
        HttpMetrics,
        HttpMetricsConfig,
    )
except ImportError:
    from utils.http import (
        SimpleRateLimiter,
        RateLimitConfig,
        build_retrying_session,
        HttpMetrics,
        HttpMetricsConfig,
    )

logger = logging.getLogger(__name__)

DEFAULT_API_KEY = "d45fad1e-06d6-4d76-85ab-b03b94666c95"
BASE_URL = "https://api.orats.io/datav2"


# ── Data Models ────────────────────────────────────────────────────


@dataclass
class ORATSIVRank:
    """IV rank and percentile data."""
    ticker: str
    trade_date: str
    iv: float
    iv_rank_1m: float  # 0-100 rank over 1 month
    iv_pct_1m: float   # 0-100 percentile over 1 month
    iv_rank_1y: float   # 0-100 rank over 1 year
    iv_pct_1y: float    # 0-100 percentile over 1 year
    updated_at: str

    @classmethod
    def from_api(cls, d: Dict) -> "ORATSIVRank":
        return cls(
            ticker=d.get("ticker", ""),
            trade_date=d.get("tradeDate", ""),
            iv=d.get("iv", 0.0),
            iv_rank_1m=d.get("ivRank1m", 0.0),
            iv_pct_1m=d.get("ivPct1m", 0.0),
            iv_rank_1y=d.get("ivRank1y", 0.0),
            iv_pct_1y=d.get("ivPct1y", 0.0),
            updated_at=d.get("updatedAt", ""),
        )

    @property
    def is_high_iv(self) -> bool:
        """IV rank > 50 on 1y basis = elevated vol environment (good for selling)."""
        return self.iv_rank_1y > 50

    @property
    def is_extreme_iv(self) -> bool:
        """IV percentile > 80 on 1y = very elevated."""
        return self.iv_pct_1y > 80


@dataclass
class ORATSSummary:
    """Rich summary data with IV term structure, skew, earnings effects."""
    ticker: str
    trade_date: str
    stock_price: float
    # IV term structure (ATM)
    iv_10d: float
    iv_20d: float
    iv_30d: float
    iv_60d: float
    iv_90d: float
    iv_6m: float
    iv_1y: float
    # Ex-earnings IV (pure vol without earnings premium)
    ex_ern_iv_30d: float
    ex_ern_iv_60d: float
    ex_ern_iv_90d: float
    # Skew at delta 25 (OTM puts)
    dlt25_iv_30d: float
    dlt25_iv_60d: float
    # Skew at delta 75 (OTM calls)
    dlt75_iv_30d: float
    dlt75_iv_60d: float
    # Forward vol
    fwd30_20: float  # 30-day forward starting in 20 days
    fwd60_30: float
    fwd90_60: float
    # Earnings
    implied_move: float
    implied_earnings_move: float
    # Confidence
    confidence: float
    # Contango (term structure shape)
    contango: float
    skewing: float
    updated_at: str
    # Raw dict for additional fields
    _raw: Dict = field(default_factory=dict, repr=False)

    @classmethod
    def from_api(cls, d: Dict) -> "ORATSSummary":
        return cls(
            ticker=d.get("ticker", ""),
            trade_date=d.get("tradeDate", ""),
            stock_price=d.get("stockPrice", 0.0),
            iv_10d=d.get("iv10d", 0.0),
            iv_20d=d.get("iv20d", 0.0),
            iv_30d=d.get("iv30d", 0.0),
            iv_60d=d.get("iv60d", 0.0),
            iv_90d=d.get("iv90d", 0.0),
            iv_6m=d.get("iv6m", 0.0),
            iv_1y=d.get("iv1y", 0.0),
            ex_ern_iv_30d=d.get("exErnIv30d", 0.0),
            ex_ern_iv_60d=d.get("exErnIv60d", 0.0),
            ex_ern_iv_90d=d.get("exErnIv90d", 0.0),
            dlt25_iv_30d=d.get("dlt25Iv30d", 0.0),
            dlt25_iv_60d=d.get("dlt25Iv60d", 0.0),
            dlt75_iv_30d=d.get("dlt75Iv30d", 0.0),
            dlt75_iv_60d=d.get("dlt75Iv60d", 0.0),
            fwd30_20=d.get("fwd30_20", 0.0),
            fwd60_30=d.get("fwd60_30", 0.0),
            fwd90_60=d.get("fwd90_60", 0.0),
            implied_move=d.get("impliedMove", 0.0),
            implied_earnings_move=d.get("impliedEarningsMove", 0.0),
            confidence=d.get("confidence", 0.0),
            contango=d.get("contango", 0.0),
            skewing=d.get("skewing", 0.0),
            updated_at=d.get("updatedAt", ""),
            _raw=d,
        )

    @property
    def put_skew_30d(self) -> float:
        """OTM put skew: dlt25 IV vs ATM IV (positive = puts are richer)."""
        return self.dlt25_iv_30d - self.iv_30d if self.iv_30d else 0.0

    @property
    def term_structure_slope(self) -> float:
        """Slope: iv_60d - iv_30d. Positive = contango, negative = backwardation."""
        return self.iv_60d - self.iv_30d

    @property
    def earnings_premium(self) -> float:
        """Earnings IV premium embedded in 30d IV."""
        return self.iv_30d - self.ex_ern_iv_30d


@dataclass
class ORATSCore:
    """Core data with historical vol, forecasts, earnings, and analytics."""
    ticker: str
    trade_date: str
    stock_price: float  # from priorCls
    market_cap: float
    # Options volume
    call_volume: int
    call_oi: int
    put_volume: int
    put_oi: int
    # ATM IV per month
    atm_iv_m1: float
    atm_iv_m2: float
    atm_iv_m3: float
    atm_iv_m4: float
    dte_m1: int
    dte_m2: int
    # Historical vol (ORATS realized)
    or_hv_20d: float
    or_hv_60d: float
    or_hv_252d: float
    # IV
    iv_30d: float
    iv_200ma: float
    # Earnings
    next_earnings: str
    days_to_next_earnings: int
    avg_earnings_move: float
    implied_earnings_move: float
    # Skew & vol-of-vol
    slope: float
    vol_of_vol: float
    # IV percentiles
    iv_pctile_1m: float
    iv_pctile_1y: float
    iv_pctile_spy: float
    # Sector
    sector_name: str
    # Correlation
    correl_spy_1m: float
    beta_1y: float
    # Raw
    _raw: Dict = field(default_factory=dict, repr=False)

    @classmethod
    def from_api(cls, d: Dict) -> "ORATSCore":
        return cls(
            ticker=d.get("ticker", ""),
            trade_date=d.get("tradeDate", ""),
            stock_price=d.get("priorCls", d.get("pxAtmIv", 0.0)),
            market_cap=d.get("mktCap", 0.0),
            call_volume=d.get("cVolu", 0),
            call_oi=d.get("cOi", 0),
            put_volume=d.get("pVolu", 0),
            put_oi=d.get("pOi", 0),
            atm_iv_m1=d.get("atmIvM1", 0.0),
            atm_iv_m2=d.get("atmIvM2", 0.0),
            atm_iv_m3=d.get("atmIvM3", 0.0),
            atm_iv_m4=d.get("atmIvM4", 0.0),
            dte_m1=d.get("dtExM1", 0),
            dte_m2=d.get("dtExM2", 0),
            or_hv_20d=d.get("orHv20d", 0.0),
            or_hv_60d=d.get("orHv60d", 0.0),
            or_hv_252d=d.get("orHv252d", 0.0),
            iv_30d=d.get("iv30d", 0.0),
            iv_200ma=d.get("iv200Ma", 0.0),
            next_earnings=d.get("nextErn", ""),
            days_to_next_earnings=d.get("daysToNextErn", 999),
            avg_earnings_move=d.get("absAvgErnMv", 0.0),
            implied_earnings_move=d.get("impliedEarningsMove", 0.0),
            slope=d.get("slope", 0.0),
            vol_of_vol=d.get("volOfVol", 0.0),
            iv_pctile_1m=d.get("ivPctile1m", 0.0),
            iv_pctile_1y=d.get("ivPctile1y", 0.0),
            iv_pctile_spy=d.get("ivPctileSpy", 0.0),
            sector_name=d.get("sectorName", ""),
            correl_spy_1m=d.get("correlSpy1m", 0.0),
            beta_1y=d.get("beta1y", 0.0),
            _raw=d,
        )

    @property
    def put_call_ratio(self) -> float:
        return self.put_volume / max(self.call_volume, 1)

    @property
    def or_hv_20d_pct(self) -> float:
        """ORATS orHv is annualized $ vol. Convert to % by dividing by price."""
        if self.stock_price > 0:
            return (self.or_hv_20d / self.stock_price) * 100
        return 0.0

    @property
    def iv_hv_spread(self) -> float:
        """IV30d (%) minus realized HV20d (%). Positive = IV premium (good for selling)."""
        return self.iv_30d - self.or_hv_20d_pct

    @property
    def iv_vs_200ma(self) -> float:
        """Current IV vs 200-day MA. >1 = elevated."""
        return self.iv_30d / max(self.iv_200ma, 0.01)

    @property
    def safe_from_earnings(self) -> bool:
        """At least 7 days from next earnings."""
        return self.days_to_next_earnings >= 7


@dataclass
class ORATSVolSurface:
    """Implied vol surface from monies/implied — vol at different moneyness levels per expiry."""
    ticker: str
    trade_date: str
    expir_date: str
    stock_price: float
    spot_price: float
    atm_iv: float
    slope: float
    deriv: float
    confidence: float
    # Vol at moneyness levels (0=deep ITM put, 50=ATM, 100=deep ITM call)
    vol_surface: Dict[int, float]  # {moneyness: vol}
    updated_at: str

    @classmethod
    def from_api(cls, d: Dict) -> "ORATSVolSurface":
        surface = {}
        for m in range(0, 105, 5):
            key = f"vol{m}"
            if key in d and d[key] is not None:
                surface[m] = d[key]
        return cls(
            ticker=d.get("ticker", ""),
            trade_date=d.get("tradeDate", ""),
            expir_date=d.get("expirDate", ""),
            stock_price=d.get("stockPrice", 0.0),
            spot_price=d.get("spotPrice", d.get("stockPrice", 0.0)),
            atm_iv=d.get("atmiv", 0.0),
            slope=d.get("slope", 0.0),
            deriv=d.get("deriv", 0.0),
            confidence=d.get("confidence", 0.0),
            vol_surface=surface,
            updated_at=d.get("updatedAt", ""),
        )

    def vol_at_moneyness(self, moneyness: int) -> Optional[float]:
        """Get vol at a moneyness level (0-100, 50=ATM)."""
        return self.vol_surface.get(moneyness)

    @property
    def otm_put_vol(self) -> float:
        """Vol at 25-delta put (~moneyness 25)."""
        return self.vol_surface.get(25, 0.0)

    @property
    def otm_call_vol(self) -> float:
        """Vol at 25-delta call (~moneyness 75)."""
        return self.vol_surface.get(75, 0.0)

    @property
    def skew(self) -> float:
        """Put skew: OTM put vol minus OTM call vol."""
        return self.otm_put_vol - self.otm_call_vol


# ── Client ─────────────────────────────────────────────────────────


class ORATSClient:
    """Client for ORATS Delayed Data API (15-min delay, rich analytics)."""

    def __init__(
        self,
        api_key: str = None,
        base_url: str = BASE_URL,
        *,
        min_interval_s: float = 0.65,  # ~92 req/min, under 100 limit
        retries: int = 3,
    ):
        self.api_key = api_key or os.getenv("ORATS_API_KEY", DEFAULT_API_KEY)
        self.base_url = base_url.rstrip("/")
        self._rl = SimpleRateLimiter(RateLimitConfig(min_interval_s=min_interval_s))
        self._metrics = HttpMetrics(HttpMetricsConfig(client_name="orats"))
        self._session = build_retrying_session(
            total=retries, backoff_factor=0.5, metrics=self._metrics
        )

    def _get(self, endpoint: str, params: dict = None, timeout: float = 15) -> Dict:
        url = f"{self.base_url}/{endpoint.lstrip('/')}"
        params = params or {}
        params["token"] = self.api_key
        self._rl.wait()
        resp = self._session.get(url, params=params, timeout=timeout)
        resp.raise_for_status()
        return resp.json()

    def flush_metrics(self):
        try:
            self._metrics.flush()
        except Exception:
            pass

    # ── Endpoints ──────────────────────────────────────────────────

    def get_iv_rank(self, ticker: str) -> Optional[ORATSIVRank]:
        """Get IV rank and percentile for a ticker."""
        try:
            data = self._get("ivrank", {"ticker": ticker})
            rows = data.get("data", [])
            return ORATSIVRank.from_api(rows[0]) if rows else None
        except Exception as e:
            logger.error(f"ORATS ivrank failed for {ticker}: {e}")
            return None

    def get_summary(self, ticker: str) -> Optional[ORATSSummary]:
        """Get rich IV summary with term structure, skew, earnings effects."""
        try:
            data = self._get("summaries", {"ticker": ticker})
            rows = data.get("data", [])
            return ORATSSummary.from_api(rows[0]) if rows else None
        except Exception as e:
            logger.error(f"ORATS summaries failed for {ticker}: {e}")
            return None

    def get_core(self, ticker: str) -> Optional[ORATSCore]:
        """Get core data: HV, IV, earnings, volume, sector, correlation."""
        try:
            data = self._get("cores", {"ticker": ticker})
            rows = data.get("data", [])
            return ORATSCore.from_api(rows[0]) if rows else None
        except Exception as e:
            logger.error(f"ORATS cores failed for {ticker}: {e}")
            return None

    def get_vol_surface(self, ticker: str) -> List[ORATSVolSurface]:
        """Get implied vol surface across all expirations."""
        try:
            data = self._get("monies/implied", {"ticker": ticker})
            rows = data.get("data", [])
            return [ORATSVolSurface.from_api(r) for r in rows]
        except Exception as e:
            logger.error(f"ORATS monies/implied failed for {ticker}: {e}")
            return []

    def get_forecast_monies(self, ticker: str) -> List[Dict]:
        """Get forecast vol surface (ORATS proprietary forward-looking)."""
        try:
            data = self._get("monies/forecast", {"ticker": ticker})
            return data.get("data", [])
        except Exception as e:
            logger.error(f"ORATS monies/forecast failed for {ticker}: {e}")
            return []

    # ── Multi-ticker convenience ───────────────────────────────────

    def get_iv_ranks(self, tickers: List[str]) -> Dict[str, ORATSIVRank]:
        """Get IV rank for multiple tickers (comma-delimited, max 10)."""
        results = {}
        # ORATS supports comma-delimited tickers, max 10
        for batch_start in range(0, len(tickers), 10):
            batch = tickers[batch_start : batch_start + 10]
            ticker_str = ",".join(batch)
            try:
                data = self._get("ivrank", {"ticker": ticker_str})
                for row in data.get("data", []):
                    ivr = ORATSIVRank.from_api(row)
                    results[ivr.ticker] = ivr
            except Exception as e:
                logger.error(f"ORATS batch ivrank failed for {ticker_str}: {e}")
        return results

    def get_cores_batch(self, tickers: List[str]) -> Dict[str, ORATSCore]:
        """Get core data for multiple tickers."""
        results = {}
        for batch_start in range(0, len(tickers), 10):
            batch = tickers[batch_start : batch_start + 10]
            ticker_str = ",".join(batch)
            try:
                data = self._get("cores", {"ticker": ticker_str})
                for row in data.get("data", []):
                    core = ORATSCore.from_api(row)
                    results[core.ticker] = core
            except Exception as e:
                logger.error(f"ORATS batch cores failed for {ticker_str}: {e}")
        return results

    # ── Pipeline Integration Helpers ───────────────────────────────

    def score_ticker_for_selling(self, ticker: str) -> Optional[Dict]:
        """
        Score a ticker for premium-selling strategies.
        Combines IV rank, IV-HV spread, term structure, earnings safety, and skew.
        Returns a dict with score (0-100) and component breakdown.
        """
        ivr = self.get_iv_rank(ticker)
        core = self.get_core(ticker)
        summary = self.get_summary(ticker)

        if not ivr or not core:
            return None

        score = 0.0
        components = {}

        # 1. IV Rank (0-30 points) — higher = better for selling
        iv_score = min(ivr.iv_rank_1y * 0.3, 30)
        components["iv_rank"] = round(iv_score, 1)
        score += iv_score

        # 2. IV-HV spread (0-20 points) — positive spread = IV premium
        iv_hv = core.iv_hv_spread
        hv_score = min(max(iv_hv * 2, 0), 20)
        components["iv_hv_spread"] = round(hv_score, 1)
        score += hv_score

        # 3. Earnings safety (0-15 points)
        if core.safe_from_earnings:
            ern_score = 15.0
        elif core.days_to_next_earnings >= 3:
            ern_score = 5.0
        else:
            ern_score = 0.0
        components["earnings_safety"] = round(ern_score, 1)
        score += ern_score

        # 4. Term structure (0-15 points) — contango = normal, good for selling
        if summary:
            ts = summary.term_structure_slope
            ts_score = min(max(ts * 100, 0), 15)  # positive slope = contango
            components["term_structure"] = round(ts_score, 1)
            score += ts_score

            # 5. Put skew richness (0-10 points) — rich skew = good for put selling
            skew_score = min(max(summary.put_skew_30d * 50, 0), 10)
            components["put_skew"] = round(skew_score, 1)
            score += skew_score

            # 6. Confidence (0-10 points) — ORATS model confidence
            conf_score = summary.confidence * 10
            components["confidence"] = round(conf_score, 1)
            score += conf_score
        else:
            components["term_structure"] = 0
            components["put_skew"] = 0
            components["confidence"] = 0

        return {
            "ticker": ticker,
            "score": round(min(score, 100), 1),
            "iv": ivr.iv,
            "iv_rank_1y": ivr.iv_rank_1y,
            "iv_pct_1y": ivr.iv_pct_1y,
            "iv_hv_spread": round(core.iv_hv_spread, 2),
            "days_to_earnings": core.days_to_next_earnings,
            "next_earnings": core.next_earnings,
            "put_call_ratio": round(core.put_call_ratio, 2),
            "stock_price": core.stock_price,
            "sector": core.sector_name,
            "components": components,
        }

    def scan_opportunities(
        self,
        tickers: List[str],
        min_score: float = 40.0,
    ) -> List[Dict]:
        """
        Scan a watchlist for premium-selling opportunities.
        Returns scored results sorted by score descending.
        """
        results = []
        for ticker in tickers:
            scored = self.score_ticker_for_selling(ticker)
            if scored and scored["score"] >= min_score:
                results.append(scored)
        results.sort(key=lambda x: x["score"], reverse=True)
        logger.info(
            f"ORATS scan: {len(results)}/{len(tickers)} tickers above {min_score} threshold"
        )
        return results
