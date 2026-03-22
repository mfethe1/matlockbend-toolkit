/**
 * Regional Pricing Multipliers
 *
 * 28 major US cities with cost-of-construction multipliers relative to the
 * national average (1.00). Provides separate material vs labor adjustments
 * since labor variance is typically higher than material variance.
 */

interface RegionalData {
  multiplier: number;
  laborMultiplier: number;
  materialMultiplier: number;
}

const REGIONAL_DATA: Record<string, RegionalData> = {
  // Tier 1 — High cost metros
  "New York, NY":       { multiplier: 1.48, laborMultiplier: 1.62, materialMultiplier: 1.30 },
  "San Francisco, CA":  { multiplier: 1.42, laborMultiplier: 1.55, materialMultiplier: 1.25 },
  "Honolulu, HI":       { multiplier: 1.38, laborMultiplier: 1.42, materialMultiplier: 1.35 },
  "Boston, MA":         { multiplier: 1.32, laborMultiplier: 1.45, materialMultiplier: 1.18 },
  "Seattle, WA":        { multiplier: 1.28, laborMultiplier: 1.38, materialMultiplier: 1.15 },
  "Los Angeles, CA":    { multiplier: 1.25, laborMultiplier: 1.35, materialMultiplier: 1.12 },
  "Washington, DC":     { multiplier: 1.24, laborMultiplier: 1.35, materialMultiplier: 1.10 },

  // Tier 2 — Above average
  "Chicago, IL":        { multiplier: 1.22, laborMultiplier: 1.32, materialMultiplier: 1.10 },
  "Minneapolis, MN":    { multiplier: 1.15, laborMultiplier: 1.22, materialMultiplier: 1.08 },
  "Denver, CO":         { multiplier: 1.14, laborMultiplier: 1.20, materialMultiplier: 1.08 },
  "Portland, OR":       { multiplier: 1.12, laborMultiplier: 1.20, materialMultiplier: 1.05 },
  "Miami, FL":          { multiplier: 1.10, laborMultiplier: 1.15, materialMultiplier: 1.05 },
  "Philadelphia, PA":   { multiplier: 1.10, laborMultiplier: 1.18, materialMultiplier: 1.02 },
  "Austin, TX":         { multiplier: 1.08, laborMultiplier: 1.12, materialMultiplier: 1.04 },

  // Tier 3 — Near national average
  "Phoenix, AZ":        { multiplier: 1.02, laborMultiplier: 1.04, materialMultiplier: 1.00 },
  "Dallas, TX":         { multiplier: 1.00, laborMultiplier: 1.02, materialMultiplier: 0.98 },
  "Indianapolis, IN":   { multiplier: 0.98, laborMultiplier: 0.96, materialMultiplier: 1.00 },
  "St. Louis, MO":      { multiplier: 0.98, laborMultiplier: 0.97, materialMultiplier: 0.99 },
  "Columbus, OH":       { multiplier: 0.97, laborMultiplier: 0.95, materialMultiplier: 0.99 },
  "Houston, TX":        { multiplier: 0.97, laborMultiplier: 0.98, materialMultiplier: 0.96 },
  "Charlotte, NC":      { multiplier: 0.95, laborMultiplier: 0.93, materialMultiplier: 0.97 },
  "Kansas City, MO":    { multiplier: 0.95, laborMultiplier: 0.93, materialMultiplier: 0.97 },

  // Tier 4 — Below average
  "Atlanta, GA":        { multiplier: 0.90, laborMultiplier: 0.88, materialMultiplier: 0.93 },
  "Nashville, TN":      { multiplier: 0.89, laborMultiplier: 0.86, materialMultiplier: 0.92 },
  "Memphis, TN":        { multiplier: 0.88, laborMultiplier: 0.85, materialMultiplier: 0.91 },
  "Birmingham, AL":     { multiplier: 0.86, laborMultiplier: 0.82, materialMultiplier: 0.90 },
  "Rural Midwest":      { multiplier: 0.84, laborMultiplier: 0.78, materialMultiplier: 0.90 },
  "Rural South":        { multiplier: 0.80, laborMultiplier: 0.74, materialMultiplier: 0.88 },
};

/**
 * Get the blended regional multiplier for a location string.
 * Falls back to 1.00 (national average) if unrecognized.
 */
export function getRegionalMultiplier(location: string): number {
  // Direct match
  if (REGIONAL_DATA[location]) {
    return REGIONAL_DATA[location].multiplier;
  }

  // Fuzzy match: check if any key is contained in the location string
  const loc = location.toLowerCase();
  for (const [key, data] of Object.entries(REGIONAL_DATA)) {
    if (loc.includes(key.toLowerCase()) || key.toLowerCase().includes(loc)) {
      return data.multiplier;
    }
  }

  return 1.00; // National average fallback
}

/**
 * Apply regional multipliers separately to material and labor cost components.
 * Returns the adjusted total unit cost.
 *
 * @param baseCost - Total base unit cost (for fallback)
 * @param materialCost - Material component of the unit cost
 * @param laborCost - Labor component of the unit cost
 * @param location - Location string to match
 * @returns Adjusted total cost
 */
export function applyRegionalMultiplier(
  baseCost: number,
  materialCost: number,
  laborCost: number,
  location: string
): number {
  const data = findRegionalData(location);

  if (!data) {
    // National average — no adjustment
    return Math.round(baseCost * 100) / 100;
  }

  const adjustedMaterial = materialCost * data.materialMultiplier;
  const adjustedLabor = laborCost * data.laborMultiplier;

  return Math.round((adjustedMaterial + adjustedLabor) * 100) / 100;
}

function findRegionalData(location: string): RegionalData | null {
  if (REGIONAL_DATA[location]) {
    return REGIONAL_DATA[location];
  }

  const loc = location.toLowerCase();
  for (const [key, data] of Object.entries(REGIONAL_DATA)) {
    if (loc.includes(key.toLowerCase()) || key.toLowerCase().includes(loc)) {
      return data;
    }
  }

  return null;
}
