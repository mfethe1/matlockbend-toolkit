/**
 * PSI Spec-Sensitive Pricing
 *
 * Adjusts concrete unit costs based on PSI strength and reinforcement specs.
 * Parses spec strings like "4000 PSI, rebar #4" into typed objects.
 */

export interface ConcreteSpec {
  psi: number;
  reinforcement?: "wire_mesh" | "rebar_#4" | "rebar_#5" | "fiber";
}

/** PSI multiplier table: percentage adjustment from 3000 PSI base */
const PSI_ADJUSTMENTS: Record<number, { pct: number; perSF: number }> = {
  2500: { pct: -0.06, perSF: 0 },
  3000: { pct: 0, perSF: 0 },
  3500: { pct: 0.04, perSF: 0 },
  4000: { pct: 0.09, perSF: 0.40 },
  5000: { pct: 0.20, perSF: 0.85 },
};

/** Reinforcement adders per SF */
const REINFORCEMENT_ADDERS: Record<string, number> = {
  wire_mesh: 0.75,
  "rebar_#4": 1.20,
  "rebar_#5": 1.65,
  fiber: 0.55,
};

/**
 * Apply concrete spec adjustments to a base unit cost.
 *
 * @param baseUnitCost - The base cost per unit from the cost database
 * @param spec - Parsed concrete specification
 * @param unit - Unit of measurement (adders only apply to SF-based units)
 * @returns Adjusted unit cost
 */
export function applyConcreteSpec(
  baseUnitCost: number,
  spec: ConcreteSpec,
  unit: string
): number {
  // Find closest PSI tier
  const psiTiers = Object.keys(PSI_ADJUSTMENTS).map(Number).sort((a, b) => a - b);
  let tier = 3000;
  for (const t of psiTiers) {
    if (spec.psi >= t) tier = t;
  }

  const adj = PSI_ADJUSTMENTS[tier] ?? { pct: 0, perSF: 0 };

  // Apply percentage adjustment
  let adjusted = baseUnitCost * (1 + adj.pct);

  // Apply per-SF adder (only for SF-based units)
  const isSFUnit = unit.toUpperCase() === "SF" || unit.toUpperCase() === "SY";
  if (isSFUnit) {
    adjusted += adj.perSF;
  }

  // Apply reinforcement adder
  if (spec.reinforcement) {
    const adder = REINFORCEMENT_ADDERS[spec.reinforcement] ?? 0;
    if (isSFUnit) {
      adjusted += adder;
    }
  }

  return Math.round(adjusted * 100) / 100;
}

/**
 * Parse a spec string like "4000 PSI, rebar #4" into a typed ConcreteSpec.
 *
 * Recognizes patterns:
 * - "4000 PSI"
 * - "4000PSI"
 * - "rebar #4", "rebar #5", "#4 rebar"
 * - "wire mesh", "WWF", "welded wire"
 * - "fiber", "fiber reinforced"
 */
export function parseConcreteSpec(specString: string): ConcreteSpec {
  const s = specString.toLowerCase();

  // Extract PSI
  const psiMatch = s.match(/(\d{4,5})\s*psi/);
  const psi = psiMatch ? parseInt(psiMatch[1], 10) : 3000;

  // Detect reinforcement
  let reinforcement: ConcreteSpec["reinforcement"];
  if (/rebar\s*#?\s*5|#5\s*rebar/.test(s)) {
    reinforcement = "rebar_#5";
  } else if (/rebar\s*#?\s*4|#4\s*rebar/.test(s)) {
    reinforcement = "rebar_#4";
  } else if (/wire\s*mesh|wwf|welded\s*wire/.test(s)) {
    reinforcement = "wire_mesh";
  } else if (/fiber/.test(s)) {
    reinforcement = "fiber";
  }

  return { psi, reinforcement };
}
