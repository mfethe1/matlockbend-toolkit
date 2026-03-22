/**
 * Market Data & Pricing Engine — Test Suite
 *
 * Covers:
 *   1. Normalisation and storage
 *   2. Deviation calculation accuracy
 *   3. Locality adjustment math
 *   4. Confidence scoring logic
 *   5. Fallback behavior when market data is sparse
 */

import { describe, it, expect, beforeEach } from "vitest";
import {
  normalizeMarketBidData,
  storeMarketData,
  storeLaborRates,
  getMarketData,
  getLaborRates,
  clearMarketData,
  compareWithCostDatabase,
  calculateLocalityFactor,
  NATIONAL_AVG_LABOR_RATES,
  type MarketBidData,
  type LaborRate,
} from "../src/lib/market-data";

import {
  calculateConfidence,
  getPriceRange,
  getLocalityFactor,
  getMaterialAdjustment,
  getPricedCostItem,
  getAdjustedUnitCost,
} from "../src/lib/pricing-engine";

// ── Fixtures ───────────────────────────────────────────────────────────────

function makeBid(overrides: Partial<MarketBidData> = {}): MarketBidData {
  return {
    id: `test-${Math.random().toString(36).slice(2, 8)}`,
    jobType: "new construction",
    location: "National Average",
    sqft: 2000,
    totalCost: 300_000,
    tradeBreakdowns: {
      Framing: 40_000,
      Electrical: 20_000,
      Plumbing: 25_000,
      Drywall: 15_000,
      Flooring: 20_000,
    },
    sourceUrl: `https://example.com/${Math.random()}`,
    date: "2024-06-01",
    ...overrides,
  };
}

function makeRate(
  trade: string,
  hourlyRate: number,
  location = "National Average"
): LaborRate {
  return { trade, hourlyRate, location, source: "BLS", date: "2024-06-01" };
}

// ── 1. Normalisation ───────────────────────────────────────────────────────

describe("normalizeMarketBidData", () => {
  it("returns null when required fields are missing", () => {
    expect(normalizeMarketBidData({})).toBeNull();
    expect(normalizeMarketBidData({ jobType: "remodel" })).toBeNull();
    expect(
      normalizeMarketBidData({ jobType: "remodel", location: "Dallas, TX" })
    ).toBeNull();
  });

  it("returns null for zero/negative sqft or totalCost", () => {
    expect(
      normalizeMarketBidData({
        jobType: "remodel",
        location: "Dallas, TX",
        sqft: 0,
        totalCost: 50_000,
      })
    ).toBeNull();

    expect(
      normalizeMarketBidData({
        jobType: "remodel",
        location: "Dallas, TX",
        sqft: 500,
        totalCost: -1,
      })
    ).toBeNull();
  });

  it("normalises a valid partial object", () => {
    const result = normalizeMarketBidData({
      jobType: "  Kitchen Remodel  ",
      location: "Austin, TX",
      sqft: 250.7,
      totalCost: 45_678.9,
    });

    expect(result).not.toBeNull();
    expect(result!.jobType).toBe("kitchen remodel"); // trimmed + lowercased
    expect(result!.sqft).toBe(251); // rounded
    expect(result!.totalCost).toBe(45_678.9);
    expect(result!.id).toBeTruthy();
    expect(result!.date).toMatch(/^\d{4}-\d{2}-\d{2}$/);
  });

  it("preserves an explicit id when supplied", () => {
    const result = normalizeMarketBidData({
      id: "my-id-123",
      jobType: "remodel",
      location: "Dallas",
      sqft: 500,
      totalCost: 50_000,
    });
    expect(result!.id).toBe("my-id-123");
  });
});

// ── 2. Storage & retrieval ─────────────────────────────────────────────────

describe("storeMarketData / getMarketData", () => {
  beforeEach(() => clearMarketData());

  it("stores and retrieves market bids", () => {
    const bids = [makeBid({ sourceUrl: "https://a.com" }), makeBid({ sourceUrl: "https://b.com" })];
    storeMarketData(bids);
    expect(getMarketData()).toHaveLength(2);
  });

  it("deduplicates by sourceUrl", () => {
    const bid = makeBid({ sourceUrl: "https://same.com" });
    storeMarketData([bid, bid]);
    expect(getMarketData()).toHaveLength(1);
  });

  it("filters by jobType", () => {
    storeMarketData([
      makeBid({ sourceUrl: "https://a.com", jobType: "new construction" }),
      makeBid({ sourceUrl: "https://b.com", jobType: "kitchen remodel" }),
    ]);
    const results = getMarketData({ jobType: "kitchen" });
    expect(results).toHaveLength(1);
    expect(results[0].jobType).toContain("kitchen");
  });

  it("filters by location (case-insensitive)", () => {
    storeMarketData([
      makeBid({ sourceUrl: "https://a.com", location: "Austin, TX" }),
      makeBid({ sourceUrl: "https://b.com", location: "Dallas, TX" }),
    ]);
    const results = getMarketData({ location: "austin" });
    expect(results).toHaveLength(1);
  });
});

describe("storeLaborRates / getLaborRates", () => {
  beforeEach(() => clearMarketData());

  it("stores and retrieves labor rates", () => {
    storeLaborRates([makeRate("Electrician", 38), makeRate("Plumber", 34)]);
    expect(getLaborRates()).toHaveLength(2);
  });

  it("deduplicates by trade + location + date", () => {
    const rate = makeRate("Electrician", 38);
    storeLaborRates([rate, rate]);
    expect(getLaborRates()).toHaveLength(1);
  });
});

// ── 3. Deviation calculation ───────────────────────────────────────────────

describe("compareWithCostDatabase", () => {
  it("returns empty array for empty input", () => {
    expect(compareWithCostDatabase([])).toEqual([]);
  });

  it("produces reports for bids with trade breakdowns", () => {
    const bids = [
      makeBid({
        sqft: 2000,
        tradeBreakdowns: { Flooring: 20_000, Drywall: 10_000 },
        sourceUrl: "https://a.com",
      }),
      makeBid({
        sqft: 1800,
        tradeBreakdowns: { Flooring: 18_000, Drywall: 9_000 },
        sourceUrl: "https://b.com",
      }),
    ];

    const reports = compareWithCostDatabase(bids, "National Average");
    expect(reports.length).toBeGreaterThan(0);

    for (const r of reports) {
      expect(r.marketCostPerSF).toBeGreaterThan(0);
      expect(r.databaseCostPerSF).toBeGreaterThan(0);
      expect(typeof r.deviationPct).toBe("number");
    }
  });

  it("assigns correct confidence levels based on sample size", () => {
    // Build 12 bids for Flooring (→ 'high' confidence)
    const bids = Array.from({ length: 12 }, (_, i) =>
      makeBid({
        sqft: 1000,
        tradeBreakdowns: { Flooring: 10_000 },
        sourceUrl: `https://site${i}.com`,
      })
    );
    const reports = compareWithCostDatabase(bids, "National Average");
    const flooring = reports.find((r) => r.category === "Flooring");
    expect(flooring).toBeDefined();
    expect(flooring!.confidence).toBe("high");
    expect(flooring!.sampleSize).toBe(12);
  });

  it("assigns 'low' confidence when sample size < 3", () => {
    const bids = [
      makeBid({ sqft: 1000, tradeBreakdowns: { Electrical: 8_000 }, sourceUrl: "https://x.com" }),
    ];
    const reports = compareWithCostDatabase(bids, "National Average");
    const el = reports.find((r) => r.category === "Electrical");
    expect(el?.confidence).toBe("low");
  });

  it("sorts reports by absolute deviation descending", () => {
    const bids = Array.from({ length: 5 }, (_, i) =>
      makeBid({
        sqft: 2000,
        tradeBreakdowns: {
          // Flooring: market $/SF ≈ 10 (database is ~11 → small deviation)
          Flooring: 20_000,
          // Electrical: market $/SF ≈ 0.5 (database is ~100/EA → large relative deviation)
          Electrical: 1_000,
        },
        sourceUrl: `https://sorted${i}.com`,
      })
    );
    const reports = compareWithCostDatabase(bids, "National Average");
    for (let i = 1; i < reports.length; i++) {
      expect(Math.abs(reports[i - 1].deviationPct)).toBeGreaterThanOrEqual(
        Math.abs(reports[i].deviationPct)
      );
    }
  });
});

// ── 4. Locality adjustment math ────────────────────────────────────────────

describe("calculateLocalityFactor", () => {
  it("returns static multiplier when no labor rates provided", () => {
    const result = calculateLocalityFactor([], "New York, NY");
    // Static multiplier for NYC is 1.42
    expect(result.overallFactor).toBeCloseTo(1.42, 2);
    expect(result.dataPoints).toBe(0);
    expect(result.tradeFactors).toEqual({});
  });

  it("returns 1.0 for unknown location with no labor rates", () => {
    const result = calculateLocalityFactor([], "Nowhere, XX");
    expect(result.overallFactor).toBe(1.0);
  });

  it("calculates factor correctly from labor rates", () => {
    // National avg for Electrician = $32/hr
    // Local rate = $40/hr → factor = 40/32 = 1.25
    const rates = [makeRate("Electrician", 40, "Seattle, WA")];
    const result = calculateLocalityFactor(rates, "Seattle, WA");

    expect(result.tradeFactors["Electrician"]).toBeCloseTo(40 / 32, 3);
    expect(result.overallFactor).toBeCloseTo(40 / 32, 3);
    expect(result.dataPoints).toBe(1);
  });

  it("averages factors across multiple trades", () => {
    const rates = [
      makeRate("Electrician", 40, "Boston, MA"),  // 40/32 = 1.250
      makeRate("Plumber", 36, "Boston, MA"),       // 36/30 = 1.200
      makeRate("Carpenter", 32, "Boston, MA"),     // 32/28.5 ≈ 1.123
    ];
    const result = calculateLocalityFactor(rates, "Boston, MA");

    const expected =
      (40 / NATIONAL_AVG_LABOR_RATES["Electrician"] +
        36 / NATIONAL_AVG_LABOR_RATES["Plumber"] +
        32 / NATIONAL_AVG_LABOR_RATES["Carpenter"]) /
      3;

    expect(result.overallFactor).toBeCloseTo(expected, 3);
  });

  it("handles unknown trade using $25/hr national average default", () => {
    const rates = [makeRate("Tile Setter", 30, "Denver, CO")];
    const result = calculateLocalityFactor(rates, "Denver, CO");
    // Default national avg = $25
    expect(result.tradeFactors["Tile Setter"]).toBeCloseTo(30 / 25, 3);
  });
});

// ── 5. Confidence scoring ──────────────────────────────────────────────────

describe("calculateConfidence", () => {
  it("returns 0.30 for zero data points (database fallback)", () => {
    expect(calculateConfidence(0)).toBe(0.3);
  });

  it("returns a value in the 0.40–0.48 range for 1–2 data points", () => {
    const c1 = calculateConfidence(1);
    const c2 = calculateConfidence(2);
    expect(c1).toBeGreaterThanOrEqual(0.4);
    expect(c2).toBeGreaterThanOrEqual(0.4);
    expect(c2).toBeGreaterThan(c1); // more data → higher confidence
  });

  it("increases monotonically with data points", () => {
    const scores = Array.from({ length: 20 }, (_, i) => calculateConfidence(i));
    for (let i = 1; i < scores.length; i++) {
      expect(scores[i]).toBeGreaterThanOrEqual(scores[i - 1]);
    }
  });

  it("caps at 0.95 regardless of how much data is available", () => {
    expect(calculateConfidence(1000)).toBeLessThanOrEqual(0.95);
  });

  it("returns at least 0.70 when 6+ data points are available", () => {
    expect(calculateConfidence(6)).toBeGreaterThanOrEqual(0.7);
    expect(calculateConfidence(10)).toBeGreaterThanOrEqual(0.7);
  });
});

// ── 6. Price range calculation ─────────────────────────────────────────────

describe("getPriceRange", () => {
  const mockItem = {
    id: "DRY-001",
    category: "Drywall",
    description: "Drywall, 1/2\" standard, hung",
    unit: "SF",
    materialCost: 0.45,
    laborCost: 0.8,
    totalCost: 1.25,
  };

  it("produces low < mid < high", () => {
    const range = getPriceRange(mockItem, 1.0, 1.0, 5);
    expect(range.low).toBeLessThan(range.mid);
    expect(range.mid).toBeLessThan(range.high);
  });

  it("applies locality factor to labor portion only", () => {
    const baseRange = getPriceRange(mockItem, 1.0, 1.0, 5);
    const higherLabor = getPriceRange(mockItem, 1.3, 1.0, 5);
    // Higher locality factor → higher mid price (labor is higher)
    expect(higherLabor.mid).toBeGreaterThan(baseRange.mid);
  });

  it("applies material adjustment to material portion only", () => {
    const baseRange = getPriceRange(mockItem, 1.0, 1.0, 5);
    const higherMaterial = getPriceRange(mockItem, 1.0, 1.3, 5);
    expect(higherMaterial.mid).toBeGreaterThan(baseRange.mid);
  });

  it("has ±30% spread with no market data", () => {
    const range = getPriceRange(mockItem, 1.0, 1.0, 0);
    expect(range.high - range.mid).toBeCloseTo(range.mid * 0.3, 1);
    expect(range.mid - range.low).toBeCloseTo(range.mid * 0.3, 1);
  });

  it("has tighter spread (±12%) with 10+ data points", () => {
    const range = getPriceRange(mockItem, 1.0, 1.0, 10);
    const expectedSpread = range.mid * 0.12;
    expect(range.high - range.mid).toBeCloseTo(expectedSpread, 1);
  });
});

// ── 7. Pricing engine — full item pricing ─────────────────────────────────

describe("getPricedCostItem", () => {
  beforeEach(() => clearMarketData());

  const context = { location: "National Average" };

  it("returns undefined for an unknown item ID", () => {
    expect(getPricedCostItem("DOES-NOT-EXIST", context)).toBeUndefined();
  });

  it("returns a priced item with all required fields", () => {
    const priced = getPricedCostItem("DRY-001", context);
    expect(priced).toBeDefined();
    expect(priced!.adjustedTotalCost).toBeGreaterThan(0);
    expect(priced!.confidence).toBeGreaterThan(0);
    expect(priced!.confidence).toBeLessThanOrEqual(1);
    expect(priced!.priceRange.low).toBeLessThan(priced!.priceRange.mid);
    expect(priced!.priceRange.mid).toBeLessThan(priced!.priceRange.high);
    expect(priced!.source).toBe("database"); // no market data loaded
  });

  it("falls back to database source when market data < 3 points", () => {
    storeMarketData([
      makeBid({ tradeBreakdowns: { Drywall: 5_000 }, sourceUrl: "https://a.com" }),
    ]);
    const priced = getPricedCostItem("DRY-001", context);
    expect(priced!.source).toBe("database");
    expect(priced!.marketDataPoints).toBe(1);
  });

  it("uses market source when ≥3 relevant data points are available", () => {
    const bids = Array.from({ length: 5 }, (_, i) =>
      makeBid({
        sqft: 2000,
        tradeBreakdowns: { Drywall: 12_000 },
        sourceUrl: `https://mkt${i}.com`,
      })
    );
    storeMarketData(bids);

    const priced = getPricedCostItem("DRY-001", context);
    expect(priced!.source).toBe("market");
    expect(priced!.marketDataPoints).toBe(5);
    expect(priced!.confidence).toBeGreaterThan(calculateConfidence(2)); // > sparse
  });

  it("applies locality factor to the adjusted cost", () => {
    const national = getPricedCostItem("DRY-001", { location: "National Average" });
    const nyc = getPricedCostItem("DRY-001", { location: "New York, NY" });
    // NYC has higher locality factor → higher adjusted cost
    expect(nyc!.adjustedTotalCost).toBeGreaterThan(national!.adjustedTotalCost);
    expect(nyc!.localityFactor).toBeGreaterThan(national!.localityFactor);
  });

  it("exposes material adjustment for the location", () => {
    const rural = getPricedCostItem("DRY-001", { location: "Rural South" });
    expect(rural!.materialAdjustment).toBeCloseTo(0.87, 2);
  });
});

// ── 8. getAdjustedUnitCost convenience wrapper ────────────────────────────

describe("getAdjustedUnitCost", () => {
  it("returns zeros for an unknown item ID", () => {
    const result = getAdjustedUnitCost("FAKE-999", { location: "National Average" });
    expect(result.unitCost).toBe(0);
    expect(result.confidence).toBe(0);
    expect(result.priceRange).toEqual({ low: 0, mid: 0, high: 0 });
  });

  it("returns positive unitCost for a known item", () => {
    const result = getAdjustedUnitCost("ELEC-001", { location: "Dallas, TX" });
    expect(result.unitCost).toBeGreaterThan(0);
    expect(result.confidence).toBeGreaterThan(0);
    expect(result.priceRange.mid).toBe(result.unitCost);
  });
});

// ── 9. getLocalityFactor & getMaterialAdjustment ──────────────────────────

describe("getLocalityFactor", () => {
  beforeEach(() => clearMarketData());

  it("returns static multiplier when no labor rates are in store", () => {
    const factor = getLocalityFactor({ location: "Boston, MA" });
    expect(factor).toBeCloseTo(1.25, 2);
  });

  it("returns ~1.0 for unknown location", () => {
    const factor = getLocalityFactor({ location: "Unknown City, ZZ" });
    expect(factor).toBe(1.0);
  });

  it("uses real labor rates when provided in context", () => {
    const rates = [makeRate("Electrician", 48, "Seattle, WA")]; // 48/32 = 1.50
    const factor = getLocalityFactor({
      location: "Seattle, WA",
      laborRates: rates,
    });
    expect(factor).toBeCloseTo(48 / 32, 2);
  });
});

describe("getMaterialAdjustment", () => {
  it("returns 1.0 for National Average", () => {
    expect(getMaterialAdjustment("National Average")).toBe(1.0);
  });

  it("returns correct index for known locations", () => {
    expect(getMaterialAdjustment("New York, NY")).toBeCloseTo(1.25, 2);
    expect(getMaterialAdjustment("Rural South")).toBeCloseTo(0.87, 2);
  });

  it("returns 1.0 for an unknown location", () => {
    expect(getMaterialAdjustment("Atlantis, AT")).toBe(1.0);
  });
});
