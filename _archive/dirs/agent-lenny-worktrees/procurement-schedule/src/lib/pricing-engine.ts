/**
 * Pricing Engine
 *
 * Replaces static cost-database lookups with data-backed price ranges,
 * locality-adjusted costs, material regional indices, and confidence scoring.
 *
 * Falls back cleanly to cost-database.ts values when market data is sparse.
 */

import {
  costDatabase,
  regionalMultipliers,
  type CostItem,
} from "./cost-database";
import {
  calculateLocalityFactor,
  getLaborRates,
  getMarketData,
  type MarketBidData,
  type LaborRate,
} from "./market-data";

// ── Types ──────────────────────────────────────────────────────────────────

export interface PriceRange {
  low: number;
  mid: number;
  high: number;
}

/** Context provided by the caller to drive locality and market adjustments. */
export interface PricingContext {
  location: string;
  jobType?: string;
  /** Pre-fetched market bids (skips in-memory store lookup if supplied). */
  marketData?: MarketBidData[];
  /** Pre-fetched labor rates (skips in-memory store lookup if supplied). */
  laborRates?: LaborRate[];
}

/** A cost-database item enriched with market-backed pricing data. */
export interface PricedCostItem extends CostItem {
  priceRange: PriceRange;
  /** Locality + material adjusted mid-range price (the recommended unit cost). */
  adjustedTotalCost: number;
  /** Multiplier applied to the labor portion (vs. national average). */
  localityFactor: number;
  /** Multiplier applied to the material portion (regional material index). */
  materialAdjustment: number;
  /** 0–1 confidence score based on market data depth. */
  confidence: number;
  /** Number of real-world data points backing this price. */
  marketDataPoints: number;
  /** Whether price came from live market data or the static database. */
  source: "market" | "database";
}

// ── Regional material cost indices ────────────────────────────────────────
// Approximated from RSMeans City Cost Index.  National average = 1.00.

const MATERIAL_INDICES: Readonly<Record<string, number>> = {
  "New York, NY": 1.25,
  "San Francisco, CA": 1.2,
  "Los Angeles, CA": 1.1,
  "Seattle, WA": 1.08,
  "Boston, MA": 1.15,
  "Chicago, IL": 1.05,
  "Denver, CO": 1.03,
  "Austin, TX": 1.02,
  "Miami, FL": 1.04,
  "Phoenix, AZ": 0.98,
  "Atlanta, GA": 0.96,
  "Dallas, TX": 0.97,
  "Houston, TX": 0.95,
  "Nashville, TN": 0.97,
  "Indianapolis, IN": 0.94,
  "Columbus, OH": 0.95,
  "Charlotte, NC": 0.94,
  "St. Louis, MO": 0.96,
  "Kansas City, MO": 0.94,
  "Birmingham, AL": 0.88,
  "Memphis, TN": 0.89,
  "Rural Midwest": 0.9,
  "Rural South": 0.87,
  "National Average": 1.0,
};

// ── Confidence scoring ─────────────────────────────────────────────────────

/**
 * Map market data point count to a 0–1 confidence score.
 *
 * ```
 *  0 points  → 0.30  (pure database fallback)
 *  1–2       → 0.40–0.48
 *  3–5       → 0.55–0.65
 *  6–10      → 0.70–0.82
 *  11+       → 0.83–0.95 (capped)
 * ```
 */
export function calculateConfidence(dataPoints: number): number {
  if (dataPoints === 0) return 0.3;
  if (dataPoints <= 2) return 0.4 + (dataPoints - 1) * 0.08;
  if (dataPoints <= 5) return 0.55 + (dataPoints - 3) * 0.05;
  if (dataPoints <= 10) return 0.7 + (dataPoints - 6) * 0.025;
  return Math.min(0.95, 0.83 + (dataPoints - 11) * 0.01);
}

// ── Locality & material helpers ────────────────────────────────────────────

/**
 * Derive the labour-cost locality factor for a given context.
 * Uses real BLS/scraped wage data when available; falls back to the
 * static `regionalMultipliers` map.
 */
export function getLocalityFactor(context: PricingContext): number {
  const laborRates =
    context.laborRates ?? getLaborRates({ location: context.location });

  if (laborRates.length > 0) {
    const factor = calculateLocalityFactor(laborRates, context.location);
    return factor.overallFactor;
  }

  return regionalMultipliers[context.location] ?? 1.0;
}

/**
 * Return the regional material cost index for a location.
 * Defaults to 1.0 (national average) for unknown locations.
 */
export function getMaterialAdjustment(location: string): number {
  return MATERIAL_INDICES[location] ?? 1.0;
}

// ── Price range ────────────────────────────────────────────────────────────

/**
 * Compute a low / mid / high price range for a cost item.
 *
 * - Labor portion is scaled by `localityFactor`.
 * - Material portion is scaled by `materialAdjustment`.
 * - Spread widens when fewer market data points are available:
 *   - 10+ points → ±12%
 *   - 5–9 points → ±18%
 *   - 1–4 points → ±25%
 *   - 0 points   → ±30%
 */
export function getPriceRange(
  costItem: CostItem,
  localityFactor: number,
  materialAdjustment: number,
  marketDataPoints: number = 0
): PriceRange {
  const adjustedMid =
    costItem.laborCost * localityFactor +
    costItem.materialCost * materialAdjustment;

  const spread =
    marketDataPoints >= 10
      ? 0.12
      : marketDataPoints >= 5
        ? 0.18
        : marketDataPoints >= 1
          ? 0.25
          : 0.3;

  return {
    low: Math.round(adjustedMid * (1 - spread) * 100) / 100,
    mid: Math.round(adjustedMid * 100) / 100,
    high: Math.round(adjustedMid * (1 + spread) * 100) / 100,
  };
}

// ── Main pricing functions ─────────────────────────────────────────────────

/**
 * Return a fully priced cost item for the given context.
 *
 * With ≥3 market data points that cover the item's category the price
 * is anchored to observed market rates; otherwise it falls back to the
 * locality-adjusted database value.
 */
export function getPricedCostItem(
  itemId: string,
  context: PricingContext
): PricedCostItem | undefined {
  const baseItem = costDatabase.find((i) => i.id === itemId);
  if (!baseItem) return undefined;

  const localityFactor = getLocalityFactor(context);
  const materialAdjustment = getMaterialAdjustment(context.location);

  // Gather relevant market bids (use context override, or in-memory store)
  const marketData =
    context.marketData ?? getMarketData({ jobType: context.jobType });

  // Only count bids that have a trade breakdown entry for this category
  const relevantData = marketData.filter(
    (d) =>
      (d.tradeBreakdowns as Record<string, number | undefined>)[
        baseItem.category
      ] != null
  );

  const marketDataPoints = relevantData.length;
  const confidence = calculateConfidence(marketDataPoints);
  const useMarketData = marketDataPoints >= 3;

  let priceRange: PriceRange;
  let adjustedTotalCost: number;
  let source: "market" | "database";

  if (useMarketData) {
    // Derive per-SF rates from market breakdowns
    const categoryRates = relevantData
      .map((d) => {
        const tradeCost = (d.tradeBreakdowns as Record<string, number>)[
          baseItem.category
        ];
        return d.sqft > 0 ? tradeCost / d.sqft : 0;
      })
      .filter((r) => r > 0);

    if (categoryRates.length > 0) {
      const avgRate =
        categoryRates.reduce((s, r) => s + r, 0) / categoryRates.length;

      const variance =
        categoryRates
          .map((r) => (r - avgRate) ** 2)
          .reduce((s, v) => s + v, 0) / categoryRates.length;
      const stdDev = Math.sqrt(variance);

      // Scale market rate back to item-level cost.
      // Market data provides an aggregate $/SF for the entire category;
      // the database item may be priced per EA/LF.  We apply a scaling
      // factor clamped to ±50% of the database value to prevent wild swings.
      const dbBase =
        baseItem.laborCost * localityFactor +
        baseItem.materialCost * materialAdjustment;

      // Estimate a "fair value" adjustment based on how market $/SF compares
      // to what the database predicts for the same category at $/SF resolution
      const dbCategoryItems = costDatabase.filter(
        (i) =>
          i.category === baseItem.category &&
          i.unit === "SF" &&
          i.totalCost > 0
      );

      const dbCategoryAvgSFCost =
        dbCategoryItems.length > 0
          ? dbCategoryItems.reduce((s, i) => s + i.totalCost, 0) /
            dbCategoryItems.length
          : null;

      let marketAdjustmentFactor = 1.0;
      if (dbCategoryAvgSFCost != null && dbCategoryAvgSFCost > 0) {
        const raw = avgRate / (dbCategoryAvgSFCost * localityFactor);
        marketAdjustmentFactor = Math.min(1.5, Math.max(0.5, raw));
      }

      adjustedTotalCost =
        Math.round(dbBase * marketAdjustmentFactor * 100) / 100;

      // Use relative standard deviation to set the spread (clamped 10–40%)
      const relativeStdDev = avgRate > 0 ? stdDev / avgRate : 0.2;
      const clampedSpread = Math.min(0.4, Math.max(0.1, relativeStdDev));

      priceRange = {
        low: Math.round(adjustedTotalCost * (1 - clampedSpread) * 100) / 100,
        mid: adjustedTotalCost,
        high: Math.round(adjustedTotalCost * (1 + clampedSpread) * 100) / 100,
      };
      source = "market";
    } else {
      // Market data exists for this job but no usable rates for this category
      priceRange = getPriceRange(
        baseItem,
        localityFactor,
        materialAdjustment,
        0
      );
      adjustedTotalCost = priceRange.mid;
      source = "database";
    }
  } else {
    // Not enough market data — use database with locality/material adjustments
    priceRange = getPriceRange(
      baseItem,
      localityFactor,
      materialAdjustment,
      marketDataPoints
    );
    adjustedTotalCost = priceRange.mid;
    source = "database";
  }

  return {
    ...baseItem,
    priceRange,
    adjustedTotalCost,
    localityFactor,
    materialAdjustment,
    confidence,
    marketDataPoints,
    source,
  };
}

/**
 * Convenience function for estimate-engine.ts integration.
 * Returns the adjusted unit cost, confidence, and price range for an item.
 *
 * Falls back to `{ unitCost: 0, confidence: 0 }` when the item ID is unknown.
 */
export function getAdjustedUnitCost(
  itemId: string,
  context: PricingContext
): { unitCost: number; confidence: number; priceRange: PriceRange } {
  const priced = getPricedCostItem(itemId, context);
  if (!priced) {
    return { unitCost: 0, confidence: 0, priceRange: { low: 0, mid: 0, high: 0 } };
  }
  return {
    unitCost: priced.adjustedTotalCost,
    confidence: priced.confidence,
    priceRange: priced.priceRange,
  };
}

/**
 * Return priced items for every entry in a given category.
 */
export function getPricedCategory(
  category: string,
  context: PricingContext
): PricedCostItem[] {
  return costDatabase
    .filter((i) => i.category.toLowerCase() === category.toLowerCase())
    .map((i) => getPricedCostItem(i.id, context))
    .filter((i): i is PricedCostItem => i !== undefined);
}
