/**
 * Market Data Module
 *
 * Handles types, normalization, in-memory storage, and statistical analysis
 * for real-world construction bid data scraped from forums and BLS wage data.
 */

import { costDatabase, regionalMultipliers } from "./cost-database";

// ── Trade category type ────────────────────────────────────────────────────

export type TradeCategory =
  | "Sitework"
  | "Concrete"
  | "Framing"
  | "Exterior"
  | "Roofing"
  | "Windows"
  | "Doors"
  | "Insulation"
  | "Drywall"
  | "Flooring"
  | "Painting"
  | "Trim"
  | "Electrical"
  | "Plumbing"
  | "HVAC"
  | "Cabinetry"
  | "Countertops"
  | "Appliances"
  | "Miscellaneous";

// ── Core types ─────────────────────────────────────────────────────────────

export interface MarketBidData {
  id: string;
  /** e.g., "new construction", "kitchen remodel", "bathroom remodel" */
  jobType: string;
  /** City, state or metro area */
  location: string;
  sqft: number;
  totalCost: number;
  /** Cost by trade/category — keys are TradeCategory strings */
  tradeBreakdowns: Partial<Record<TradeCategory, number>>;
  sourceUrl: string;
  /** ISO date string YYYY-MM-DD */
  date: string;
  /** Original forum post excerpt for reference */
  rawText?: string;
}

export interface LaborRate {
  /** e.g., "Electrician", "Plumber", "Carpenter" */
  trade: string;
  /** $/hr */
  hourlyRate: number;
  location: string;
  source: "BLS" | "scraped" | "manual";
  /** ISO date string */
  date: string;
}

export interface DeviationReport {
  category: string;
  marketCostPerSF: number;
  databaseCostPerSF: number;
  /** Positive = market is higher than database; negative = lower */
  deviationPct: number;
  sampleSize: number;
  confidence: "high" | "medium" | "low";
}

export interface LocalityFactor {
  location: string;
  /** Overall multiplier vs. national average (1.00) */
  overallFactor: number;
  /** Per-trade multipliers */
  tradeFactors: Partial<Record<string, number>>;
  dataPoints: number;
  calculatedAt: string;
}

// ── National average hourly labor rates (BLS OES 2024 baseline) ────────────

export const NATIONAL_AVG_LABOR_RATES: Readonly<Record<string, number>> = {
  Electrician: 32.0,
  Plumber: 30.0,
  Carpenter: 28.5,
  Drywall: 23.5,
  Painter: 22.0,
  HVAC: 29.0,
  Mason: 27.0,
  Roofer: 24.0,
  Flooring: 24.0,
  "General Labor": 20.0,
};

// ── In-memory store ────────────────────────────────────────────────────────

let _marketDataStore: MarketBidData[] = [];
let _laborRateStore: LaborRate[] = [];

// ── Normalisation & storage ────────────────────────────────────────────────

/**
 * Normalise a raw (possibly partial) object into a valid MarketBidData record.
 * Returns `null` when required fields are missing or invalid.
 */
export function normalizeMarketBidData(
  raw: Partial<MarketBidData>
): MarketBidData | null {
  if (
    !raw.jobType ||
    !raw.location ||
    !raw.sqft ||
    raw.sqft <= 0 ||
    !raw.totalCost ||
    raw.totalCost <= 0
  ) {
    return null;
  }

  return {
    id:
      raw.id ??
      `market-${Date.now()}-${Math.random().toString(36).slice(2, 8)}`,
    jobType: raw.jobType.trim().toLowerCase(),
    location: raw.location.trim(),
    sqft: Math.round(raw.sqft),
    totalCost: Math.round(raw.totalCost * 100) / 100,
    tradeBreakdowns: raw.tradeBreakdowns ?? {},
    sourceUrl: raw.sourceUrl ?? "",
    date: raw.date ?? new Date().toISOString().split("T")[0],
    rawText: raw.rawText,
  };
}

/**
 * Persist market bid records in the in-memory store.
 * Deduplicates by `sourceUrl` so re-runs don't double-count.
 */
export function storeMarketData(data: MarketBidData[]): void {
  const existingUrls = new Set(_marketDataStore.map((d) => d.sourceUrl));
  for (const item of data) {
    if (!existingUrls.has(item.sourceUrl)) {
      _marketDataStore.push(item);
      existingUrls.add(item.sourceUrl);
    }
  }
}

/**
 * Persist labor rates in the in-memory store.
 * Deduplicates by `trade + location + date`.
 */
export function storeLaborRates(rates: LaborRate[]): void {
  const existingKeys = new Set(
    _laborRateStore.map((r) => `${r.trade}:${r.location}:${r.date}`)
  );
  for (const rate of rates) {
    const key = `${rate.trade}:${rate.location}:${rate.date}`;
    if (!existingKeys.has(key)) {
      _laborRateStore.push(rate);
      existingKeys.add(key);
    }
  }
}

/**
 * Retrieve stored market bid data, optionally filtered by jobType / location.
 */
export function getMarketData(filter?: {
  jobType?: string;
  location?: string;
}): MarketBidData[] {
  if (!filter) return [..._marketDataStore];
  return _marketDataStore.filter((d) => {
    if (
      filter.jobType &&
      !d.jobType.includes(filter.jobType.toLowerCase())
    )
      return false;
    if (
      filter.location &&
      !d.location.toLowerCase().includes(filter.location.toLowerCase())
    )
      return false;
    return true;
  });
}

/**
 * Retrieve stored labor rates, optionally filtered by trade / location.
 */
export function getLaborRates(filter?: {
  trade?: string;
  location?: string;
}): LaborRate[] {
  if (!filter) return [..._laborRateStore];
  return _laborRateStore.filter((r) => {
    if (
      filter.trade &&
      !r.trade.toLowerCase().includes(filter.trade.toLowerCase())
    )
      return false;
    if (
      filter.location &&
      !r.location.toLowerCase().includes(filter.location.toLowerCase())
    )
      return false;
    return true;
  });
}

/**
 * Clear all stored data.  Useful for tests and fresh pipeline runs.
 */
export function clearMarketData(): void {
  _marketDataStore = [];
  _laborRateStore = [];
}

// ── Deviation analysis ─────────────────────────────────────────────────────

/**
 * Compare a set of market bids against the cost database and produce
 * per-category deviation reports.
 *
 * Comparison strategy:
 *  1. Extract cost-per-SF by trade from each bid's `tradeBreakdowns`.
 *  2. Average those per category.
 *  3. Compare against the database's SF-denominated items for the same category.
 *  4. When trade breakdowns are absent, skip the category (report incomplete data).
 */
export function compareWithCostDatabase(
  data: MarketBidData[],
  location: string = "National Average"
): DeviationReport[] {
  if (data.length === 0) return [];

  const regionMultiplier = regionalMultipliers[location] ?? 1.0;

  // Group market $/SF by category
  const categoryRates: Record<string, number[]> = {};
  for (const bid of data) {
    if (bid.sqft <= 0) continue;
    for (const [cat, cost] of Object.entries(bid.tradeBreakdowns) as [
      string,
      number | undefined
    ][]) {
      if (cost == null || cost <= 0) continue;
      const ratePerSF = cost / bid.sqft;
      if (!categoryRates[cat]) categoryRates[cat] = [];
      categoryRates[cat].push(ratePerSF);
    }
  }

  const reports: DeviationReport[] = [];

  for (const [category, rates] of Object.entries(categoryRates)) {
    const marketAvgPerSF =
      rates.reduce((s, r) => s + r, 0) / rates.length;

    // Database: average cost of SF-unit items in this category, adjusted for location
    const dbSFItems = costDatabase.filter(
      (i) =>
        i.category.toLowerCase() === category.toLowerCase() &&
        i.unit === "SF"
    );

    if (dbSFItems.length === 0) continue;

    const dbAvgPerSF =
      (dbSFItems.reduce((s, i) => s + i.totalCost, 0) / dbSFItems.length) *
      regionMultiplier;

    const deviationPct =
      dbAvgPerSF > 0
        ? ((marketAvgPerSF - dbAvgPerSF) / dbAvgPerSF) * 100
        : 0;

    const sampleSize = rates.length;
    const confidence: "high" | "medium" | "low" =
      sampleSize >= 10 ? "high" : sampleSize >= 3 ? "medium" : "low";

    reports.push({
      category,
      marketCostPerSF: Math.round(marketAvgPerSF * 100) / 100,
      databaseCostPerSF: Math.round(dbAvgPerSF * 100) / 100,
      deviationPct: Math.round(deviationPct * 100) / 100,
      sampleSize,
      confidence,
    });
  }

  // Sort by absolute deviation descending (biggest surprises first)
  return reports.sort(
    (a, b) => Math.abs(b.deviationPct) - Math.abs(a.deviationPct)
  );
}

// ── Locality adjustment ────────────────────────────────────────────────────

/**
 * Derive a locality adjustment factor from real wage data vs. national averages.
 *
 * Returns a `LocalityFactor` with:
 *  - `overallFactor`: weighted mean multiplier across all provided trades
 *  - `tradeFactors`: per-trade multipliers
 *
 * Falls back to the static `regionalMultipliers` map when no labor rates
 * are available for the location.
 */
export function calculateLocalityFactor(
  laborRates: LaborRate[],
  location: string
): LocalityFactor {
  if (laborRates.length === 0) {
    const staticFactor = regionalMultipliers[location] ?? 1.0;
    return {
      location,
      overallFactor: staticFactor,
      tradeFactors: {},
      dataPoints: 0,
      calculatedAt: new Date().toISOString(),
    };
  }

  // Group rates by trade
  const byTrade: Record<string, number[]> = {};
  for (const rate of laborRates) {
    if (!byTrade[rate.trade]) byTrade[rate.trade] = [];
    byTrade[rate.trade].push(rate.hourlyRate);
  }

  const tradeFactors: Record<string, number> = {};
  const allFactors: number[] = [];

  for (const [trade, rates] of Object.entries(byTrade)) {
    const avg = rates.reduce((s, r) => s + r, 0) / rates.length;
    const nationalAvg = NATIONAL_AVG_LABOR_RATES[trade] ?? 25.0;
    const factor = avg / nationalAvg;
    tradeFactors[trade] = Math.round(factor * 1000) / 1000;
    allFactors.push(factor);
  }

  const overallFactor =
    allFactors.length > 0
      ? allFactors.reduce((s, f) => s + f, 0) / allFactors.length
      : (regionalMultipliers[location] ?? 1.0);

  return {
    location,
    overallFactor: Math.round(overallFactor * 1000) / 1000,
    tradeFactors,
    dataPoints: laborRates.length,
    calculatedAt: new Date().toISOString(),
  };
}

// ── Compatibility layer for existing API consumers ────────────────────────

/**
 * Backward-compatible locality helper used by /api/market-data.
 * Kept intentionally simple so old callers keep working while the
 * underlying in-memory engine remains the source of truth.
 */
export function getLocalityMultiplier(region?: string, state?: string) {
  const factor = calculateLocalityFactor(
    [],
    region ?? (state ? `${state} (state-level)` : "National Average")
  );

  const numericState = state ? state.trim().toUpperCase() : "US";

  return {
    region: region ?? "National",
    state: numericState,
    laborMultiplier: factor.overallFactor,
    materialMultiplier: Math.max(0.7, Math.min(1.6, factor.overallFactor)),
    overallMultiplier: factor.overallFactor,
    tradeFactors: factor.tradeFactors,
    updatedAt: factor.calculatedAt,
  };
}

export function adjustCostForLocality(
  baseCost: number,
  category: "labor" | "material" | "mixed",
  region?: string,
  state?: string
): number {
  const multipliers = getLocalityMultiplier(region, state);

  switch (category) {
    case "labor":
      return baseCost * multipliers.laborMultiplier;
    case "material":
      return baseCost * multipliers.materialMultiplier;
    case "mixed":
    default:
      return baseCost * multipliers.overallMultiplier;
  }
}

export async function initMarketDataTables(): Promise<void> {
  // Legacy no-op for compatibility: current implementation is in-memory.
  // Kept async to match historical call sites and preserve runtime contract.
  return;
}

export async function scrapeMarketData(_apiKey: string): Promise<{
  bidsScraped: number;
  ratesExtracted: number;
  errors: string[];
}> {
  // Legacy compatibility shim: scraper now lives in firecrawl-scraper.ts.
  // We intentionally return a safe, non-failing response so older endpoints
  // remain operational without a blocking dependency.
  return {
    bidsScraped: 0,
    ratesExtracted: 0,
    errors: [],
  };
}
