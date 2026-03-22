/**
 * Cost Lookup Tools — Query cost database and regional pricing
 */

import { getLocalityMultiplier } from "@/lib/market-data";
import type { AgentTool } from "../runtime";

// ─── Cost Database (Phase 1: Hardcoded, Phase 2: Supabase) ───

interface CostEntry {
  category: string;
  description: string;
  unitCost: number;
  unit: string;
  source: string;
  lastUpdated: string;
}

// Residential construction cost reference data (2024-2025 national averages)
const COST_DATABASE: CostEntry[] = [
  // Concrete
  { category: "Concrete", description: "4\" concrete slab on grade", unitCost: 8.50, unit: "SF", source: "national_avg", lastUpdated: "2025-01" },
  { category: "Concrete", description: "Concrete footings", unitCost: 12.00, unit: "LF", source: "national_avg", lastUpdated: "2025-01" },
  { category: "Concrete", description: "Foundation wall 8\"", unitCost: 22.00, unit: "SF", source: "national_avg", lastUpdated: "2025-01" },
  { category: "Concrete", description: "Rebar #4", unitCost: 1.20, unit: "LF", source: "national_avg", lastUpdated: "2025-01" },
  
  // Framing
  { category: "Framing", description: "2x4 wall framing", unitCost: 4.50, unit: "SF", source: "national_avg", lastUpdated: "2025-01" },
  { category: "Framing", description: "2x6 wall framing", unitCost: 5.75, unit: "SF", source: "national_avg", lastUpdated: "2025-01" },
  { category: "Framing", description: "Roof trusses (standard)", unitCost: 8.00, unit: "SF", source: "national_avg", lastUpdated: "2025-01" },
  { category: "Framing", description: "OSB sheathing 7/16\"", unitCost: 2.25, unit: "SF", source: "national_avg", lastUpdated: "2025-01" },
  { category: "Framing", description: "Engineered floor joists", unitCost: 6.50, unit: "SF", source: "national_avg", lastUpdated: "2025-01" },
  
  // Electrical
  { category: "Electrical", description: "200A service panel", unitCost: 2800.00, unit: "EA", source: "national_avg", lastUpdated: "2025-01" },
  { category: "Electrical", description: "Standard outlet (installed)", unitCost: 185.00, unit: "EA", source: "national_avg", lastUpdated: "2025-01" },
  { category: "Electrical", description: "GFCI outlet (installed)", unitCost: 225.00, unit: "EA", source: "national_avg", lastUpdated: "2025-01" },
  { category: "Electrical", description: "Recessed light fixture", unitCost: 165.00, unit: "EA", source: "national_avg", lastUpdated: "2025-01" },
  { category: "Electrical", description: "Romex 12/2 wire", unitCost: 0.85, unit: "LF", source: "national_avg", lastUpdated: "2025-01" },
  
  // Plumbing
  { category: "Plumbing", description: "Plumbing rough-in (per fixture)", unitCost: 450.00, unit: "EA", source: "national_avg", lastUpdated: "2025-01" },
  { category: "Plumbing", description: "Water heater (50 gal, gas)", unitCost: 1800.00, unit: "EA", source: "national_avg", lastUpdated: "2025-01" },
  { category: "Plumbing", description: "PEX supply line 3/4\"", unitCost: 3.50, unit: "LF", source: "national_avg", lastUpdated: "2025-01" },
  { category: "Plumbing", description: "Standard toilet (installed)", unitCost: 650.00, unit: "EA", source: "national_avg", lastUpdated: "2025-01" },
  { category: "Plumbing", description: "Standard sink (installed)", unitCost: 550.00, unit: "EA", source: "national_avg", lastUpdated: "2025-01" },
  
  // HVAC
  { category: "HVAC", description: "Central AC system (3 ton)", unitCost: 6500.00, unit: "EA", source: "national_avg", lastUpdated: "2025-01" },
  { category: "HVAC", description: "Gas furnace (80k BTU)", unitCost: 3500.00, unit: "EA", source: "national_avg", lastUpdated: "2025-01" },
  { category: "HVAC", description: "Ductwork (per SF of conditioned space)", unitCost: 3.50, unit: "SF", source: "national_avg", lastUpdated: "2025-01" },
  
  // Insulation
  { category: "Insulation", description: "Fiberglass batt R-13 (walls)", unitCost: 1.50, unit: "SF", source: "national_avg", lastUpdated: "2025-01" },
  { category: "Insulation", description: "Blown-in R-38 (attic)", unitCost: 2.25, unit: "SF", source: "national_avg", lastUpdated: "2025-01" },
  { category: "Insulation", description: "Spray foam closed cell 2\"", unitCost: 3.75, unit: "SF", source: "national_avg", lastUpdated: "2025-01" },
  
  // Drywall
  { category: "Drywall", description: "1/2\" drywall (hung, taped, finished)", unitCost: 3.50, unit: "SF", source: "national_avg", lastUpdated: "2025-01" },
  { category: "Drywall", description: "5/8\" moisture-resistant drywall", unitCost: 4.25, unit: "SF", source: "national_avg", lastUpdated: "2025-01" },
  
  // Roofing
  { category: "Roofing", description: "Asphalt shingles (30-yr)", unitCost: 5.50, unit: "SF", source: "national_avg", lastUpdated: "2025-01" },
  { category: "Roofing", description: "Metal roofing (standing seam)", unitCost: 14.00, unit: "SF", source: "national_avg", lastUpdated: "2025-01" },
  { category: "Roofing", description: "Synthetic underlayment", unitCost: 0.65, unit: "SF", source: "national_avg", lastUpdated: "2025-01" },
  { category: "Roofing", description: "Aluminum gutters (5\")", unitCost: 12.00, unit: "LF", source: "national_avg", lastUpdated: "2025-01" },
  
  // Painting
  { category: "Painting", description: "Interior paint (2 coats, walls)", unitCost: 3.00, unit: "SF", source: "national_avg", lastUpdated: "2025-01" },
  { category: "Painting", description: "Exterior paint (2 coats)", unitCost: 4.50, unit: "SF", source: "national_avg", lastUpdated: "2025-01" },
  { category: "Painting", description: "Primer coat", unitCost: 1.25, unit: "SF", source: "national_avg", lastUpdated: "2025-01" },
  
  // Flooring
  { category: "Flooring", description: "Hardwood flooring (oak, installed)", unitCost: 12.00, unit: "SF", source: "national_avg", lastUpdated: "2025-01" },
  { category: "Flooring", description: "Ceramic tile (installed)", unitCost: 15.00, unit: "SF", source: "national_avg", lastUpdated: "2025-01" },
  { category: "Flooring", description: "LVP flooring (installed)", unitCost: 7.50, unit: "SF", source: "national_avg", lastUpdated: "2025-01" },
  { category: "Flooring", description: "Carpet (mid-grade, installed)", unitCost: 6.00, unit: "SF", source: "national_avg", lastUpdated: "2025-01" },
  
  // General
  { category: "General", description: "Building permit", unitCost: 2500.00, unit: "EA", source: "national_avg", lastUpdated: "2025-01" },
  { category: "General", description: "Dumpster (30 yd, 2-week)", unitCost: 650.00, unit: "EA", source: "national_avg", lastUpdated: "2025-01" },
  { category: "General", description: "General cleanup", unitCost: 0.75, unit: "SF", source: "national_avg", lastUpdated: "2025-01" },
  { category: "General", description: "Builder's risk insurance", unitCost: 1500.00, unit: "EA", source: "national_avg", lastUpdated: "2025-01" },
];

// ─── Tools ───

export function createCostLookupTools(): AgentTool[] {
  return [
    {
      name: "lookup_cost",
      description:
        "Look up construction material or labor costs from the cost database. Search by category and/or keyword. Returns national average unit costs that can be adjusted by region.",
      input_schema: {
        type: "object" as const,
        properties: {
          category: {
            type: "string",
            description: "Filter by category (Concrete, Framing, Electrical, Plumbing, HVAC, Insulation, Drywall, Roofing, Painting, Flooring, General).",
          },
          keyword: {
            type: "string",
            description: "Search keyword to match against item descriptions.",
          },
        },
        required: [],
      },
      creditCost: 0,
      handler: async (input) => {
        let results = [...COST_DATABASE];

        const category = input.category as string | undefined;
        const keyword = input.keyword as string | undefined;

        if (category) {
          results = results.filter(
            (r) => r.category.toLowerCase() === category.toLowerCase()
          );
        }

        if (keyword) {
          const kw = keyword.toLowerCase();
          results = results.filter((r) => r.description.toLowerCase().includes(kw));
        }

        if (results.length === 0) {
          return {
            results: [],
            message: `No cost data found${category ? ` in category "${category}"` : ""}${keyword ? ` matching "${keyword}"` : ""}. Available categories: ${[...new Set(COST_DATABASE.map((r) => r.category))].join(", ")}`,
          };
        }

        return {
          results: results.map((r) => ({
            category: r.category,
            description: r.description,
            unitCost: r.unitCost,
            unit: r.unit,
            source: r.source,
            note: "National average — apply regional multiplier for local pricing.",
          })),
          count: results.length,
        };
      },
    },

    {
      name: "get_regional_multiplier",
      description:
        "Get the regional cost multiplier for a specific location. Construction costs vary significantly by region — this adjusts national averages to local pricing.",
      input_schema: {
        type: "object" as const,
        properties: {
          state: { type: "string", description: "US state (e.g., 'CA', 'TX', 'NY')." },
          city: { type: "string", description: "City name (optional, for more precise adjustment)." },
          zip_code: { type: "string", description: "ZIP code (optional, most precise)." },
        },
        required: [],
      },
      creditCost: 0,
      handler: async (input) => {
        const state = input.state as string | undefined;
        const city = input.city as string | undefined;
        const zipCode = input.zip_code as string | undefined;

        // Use existing market-data module if available
        try {
          const location = zipCode || city || state || "US";
          const result = await getLocalityMultiplier(location);
          // getLocalityMultiplier may return an object or a number
          const multiplier = typeof result === "number" ? result : (result as Record<string, unknown>)?.overallMultiplier as number || 1.0;
          return {
            location,
            multiplier,
            interpretation:
              multiplier > 1.1
                ? `Costs in ${location} are ${((multiplier - 1) * 100).toFixed(0)}% above national average.`
                : multiplier < 0.9
                  ? `Costs in ${location} are ${((1 - multiplier) * 100).toFixed(0)}% below national average.`
                  : `Costs in ${location} are near the national average.`,
            example: `A $10.00/SF national average item would cost ~$${(10 * multiplier).toFixed(2)}/SF in ${location}.`,
          };
        } catch {
          // Fallback to hardcoded state multipliers
          const stateMultipliers: Record<string, number> = {
            CA: 1.30, NY: 1.35, MA: 1.25, WA: 1.20, CT: 1.22,
            NJ: 1.25, HI: 1.40, AK: 1.35, DC: 1.28, IL: 1.15,
            CO: 1.10, OR: 1.12, MN: 1.08, FL: 1.05, TX: 0.95,
            GA: 0.92, NC: 0.93, TN: 0.90, OH: 0.92, IN: 0.90,
            AL: 0.85, MS: 0.82, AR: 0.83, WV: 0.85, KY: 0.88,
          };

          const stateCode = (state || "").toUpperCase().slice(0, 2);
          const multiplier = stateMultipliers[stateCode] || 1.0;

          return {
            location: stateCode || "Unknown",
            multiplier,
            source: "hardcoded_state_avg",
            interpretation:
              multiplier !== 1.0
                ? `Estimated ${stateCode} multiplier: ${multiplier}x national average.`
                : "No state-specific data available — using national average.",
          };
        }
      },
    },
  ];
}
