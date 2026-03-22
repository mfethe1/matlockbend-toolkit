/**
 * BLS Producer Price Index + Location Factor connectors
 * Free data sources for material cost validation
 */

// ─── BLS Material Price Indexes ─────────────────────────────

/**
 * BLS Series IDs for construction-relevant materials
 * See: https://www.bls.gov/ppi/
 */
const BLS_SERIES: Record<string, { seriesId: string; label: string }> = {
  concrete_ready_mix: { seriesId: "PCU327320327320", label: "Ready-Mix Concrete" },
  concrete_block: { seriesId: "PCU327331327331", label: "Concrete Block & Brick" },
  steel_structural: { seriesId: "PCU331110331110", label: "Iron & Steel" },
  lumber_softwood: { seriesId: "PCU321113321113", label: "Sawmills & Wood" },
  pvc_pipe: { seriesId: "PCU326122326122", label: "Plastics Pipe & Fittings" },
  copper_wire: { seriesId: "PCU331420331420", label: "Copper Rolling & Drawing" },
  asphalt_paving: { seriesId: "PCU324121324121", label: "Asphalt Paving Mixtures" },
  gypsum_drywall: { seriesId: "PCU327420327420", label: "Gypsum Products" },
  insulation: { seriesId: "PCU327993327993", label: "Mineral Wool" },
  roofing: { seriesId: "PCU324122324122", label: "Asphalt Shingles & Coating" },
  glass_flat: { seriesId: "PCU327211327211", label: "Flat Glass" },
  electrical_wire: { seriesId: "PCU335929335929", label: "Communication & Energy Wire" },
};

interface BLSDataPoint {
  year: string;
  period: string;
  periodName: string;
  value: string;
  footnotes: Array<{ code: string; text: string }>;
}

interface BLSResponse {
  status: string;
  Results: {
    series: Array<{
      seriesID: string;
      data: BLSDataPoint[];
    }>;
  };
}

/**
 * Fetch latest price index from BLS for a given material category.
 * Free tier: 25 queries/day without key, 500/day with key.
 */
export async function getBLSPriceIndex(
  material: keyof typeof BLS_SERIES,
  years: number = 2
): Promise<{
  current: number;
  previous: number;
  changePercent: number;
  label: string;
  dataPoints: Array<{ date: string; value: number }>;
} | null> {
  const series = BLS_SERIES[material];
  if (!series) return null;

  const currentYear = new Date().getFullYear();
  const startYear = currentYear - years;

  const apiKey = process.env.BLS_API_KEY;
  const url = apiKey
    ? "https://api.bls.gov/publicAPI/v2/timeseries/data/"
    : "https://api.bls.gov/publicAPI/v1/timeseries/data/";

  const body: Record<string, unknown> = {
    seriesid: [series.seriesId],
    startyear: String(startYear),
    endyear: String(currentYear),
  };
  if (apiKey) body.registrationkey = apiKey;

  try {
    const res = await fetch(url, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(body),
    });

    if (!res.ok) return null;
    const data: BLSResponse = await res.json();

    if (data.status !== "REQUEST_SUCCEEDED") return null;

    const points = data.Results.series[0]?.data || [];
    if (points.length < 2) return null;

    // BLS data is newest-first
    const current = parseFloat(points[0].value);
    const previous = parseFloat(points[points.length - 1].value);
    const changePercent = ((current - previous) / previous) * 100;

    return {
      current,
      previous,
      changePercent: Math.round(changePercent * 10) / 10,
      label: series.label,
      dataPoints: points
        .map((p) => ({
          date: `${p.year}-${p.period.replace("M", "")}`,
          value: parseFloat(p.value),
        }))
        .reverse(),
    };
  } catch {
    return null;
  }
}

/**
 * Get all available material indexes for a validation report.
 */
export async function getAllMaterialIndexes(): Promise<
  Array<{
    material: string;
    label: string;
    current: number;
    changePercent: number;
  }>
> {
  const results = [];
  // Batch to avoid rate limits
  for (const [material] of Object.entries(BLS_SERIES)) {
    const data = await getBLSPriceIndex(material as keyof typeof BLS_SERIES, 1);
    if (data) {
      results.push({
        material,
        label: data.label,
        current: data.current,
        changePercent: data.changePercent,
      });
    }
    // BLS rate limit: ~25/day free tier. Small delay.
    await new Promise((r) => setTimeout(r, 200));
  }
  return results;
}

// ─── Location Cost Factor ───────────────────────────────────

/**
 * Regional cost multipliers relative to national average (1.0).
 * Source: ENR Construction Cost Index + BLS area data.
 * Updated quarterly. Eventually replace with live API.
 */
const LOCATION_FACTORS: Record<string, number> = {
  // Major metros
  "new york": 1.42,
  "san francisco": 1.38,
  "los angeles": 1.25,
  "chicago": 1.18,
  "boston": 1.30,
  "seattle": 1.22,
  "washington dc": 1.20,
  "denver": 1.08,
  "miami": 1.05,
  "dallas": 0.95,
  "houston": 0.93,
  "atlanta": 0.92,
  "phoenix": 0.96,
  "las vegas": 1.02,
  "portland": 1.12,
  "minneapolis": 1.10,
  "detroit": 1.05,
  "philadelphia": 1.22,
  "nashville": 0.95,
  "austin": 0.97,
  "charlotte": 0.90,
  "indianapolis": 0.94,
  "columbus": 0.95,
  "san antonio": 0.88,
  "jacksonville": 0.88,
  "memphis": 0.87,
  "louisville": 0.92,
  "birmingham": 0.86,
  "tampa": 0.95,
  "orlando": 0.93,
  "raleigh": 0.91,
  "sacramento": 1.15,
  "kansas city": 0.98,
  "st louis": 1.02,
  "pittsburgh": 1.05,
  "salt lake city": 0.97,
  "cincinnati": 0.96,
  "milwaukee": 1.05,
  "oklahoma city": 0.85,
  "richmond": 0.93,
  "new orleans": 0.90,
  "cleveland": 1.00,
  "tucson": 0.90,
  "omaha": 0.93,
  "boise": 0.92,
  "des moines": 0.94,
  // State-level fallbacks
  california: 1.25,
  "new york state": 1.15,
  texas: 0.92,
  florida: 0.95,
  illinois: 1.05,
  ohio: 0.97,
  georgia: 0.90,
  virginia: 0.95,
  washington: 1.15,
  colorado: 1.05,
  indiana: 0.94,
  pennsylvania: 1.08,
  // National average
  national: 1.0,
};

/**
 * Get the cost multiplier for a location.
 * Tries city match, then state, then returns 1.0.
 */
export function getLocationFactor(location: string): {
  factor: number;
  matchedLocation: string;
  confidence: "exact" | "state" | "national";
} {
  const lower = location.toLowerCase().trim();

  // Try exact city match
  for (const [key, factor] of Object.entries(LOCATION_FACTORS)) {
    if (lower.includes(key) || key.includes(lower)) {
      return { factor, matchedLocation: key, confidence: "exact" };
    }
  }

  // Try state abbreviation
  const stateMap: Record<string, string> = {
    AL: "birmingham", AK: "national", AZ: "phoenix", AR: "national",
    CA: "california", CO: "colorado", CT: "boston", DE: "philadelphia",
    FL: "florida", GA: "georgia", HI: "national", ID: "boise",
    IL: "illinois", IN: "indiana", IA: "des moines", KS: "kansas city",
    KY: "louisville", LA: "new orleans", ME: "boston", MD: "washington dc",
    MA: "boston", MI: "detroit", MN: "minneapolis", MS: "memphis",
    MO: "st louis", MT: "national", NE: "omaha", NV: "las vegas",
    NH: "boston", NJ: "new york", NM: "national", NY: "new york state",
    NC: "charlotte", ND: "national", OH: "ohio", OK: "oklahoma city",
    OR: "portland", PA: "pennsylvania", RI: "boston", SC: "charlotte",
    SD: "national", TN: "nashville", TX: "texas", UT: "salt lake city",
    VT: "boston", VA: "virginia", WA: "washington", WV: "national",
    WI: "milwaukee", WY: "national",
  };

  for (const [abbr, city] of Object.entries(stateMap)) {
    if (lower === abbr.toLowerCase() || lower.includes(abbr.toLowerCase())) {
      const factor = LOCATION_FACTORS[city] || 1.0;
      return { factor, matchedLocation: city, confidence: "state" };
    }
  }

  return { factor: 1.0, matchedLocation: "national average", confidence: "national" };
}

/**
 * Apply location factor to a cost value.
 */
export function adjustForLocation(
  baseCost: number,
  location: string
): { adjustedCost: number; factor: number; location: string } {
  const { factor, matchedLocation } = getLocationFactor(location);
  return {
    adjustedCost: Math.round(baseCost * factor * 100) / 100,
    factor,
    location: matchedLocation,
  };
}
