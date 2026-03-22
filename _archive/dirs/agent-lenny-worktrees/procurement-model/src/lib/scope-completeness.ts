/**
 * Scope Completeness Engine
 *
 * Research-backed: RSMeans methodology requires following the ORDER OF CONSTRUCTION.
 * When a primary scope is detected, all associated trade items are automatically
 * bundled so nothing gets missed.
 *
 * Based on:
 * - RSMeans 2025 residential estimating checklist
 * - Xactimate standard line item bundles
 * - Buildxact indirect cost guidance (permits, insurance, admin, toilets, fencing)
 * - Industry practice: 5-15% waste on all materials
 */

import { searchCostItems, applyRegionalAdjustment } from "./cost-database";
import type { LineItem } from "@/types/estimate";
import { v4 as uuidv4 } from "uuid";

// ── Waste factors by material category ──────────────────────────────────────
// Source: ConstructionOnline guide, RSMeans best practices
export const WASTE_FACTORS: Record<string, number> = {
  "Tile": 1.12,           // 12% waste — cuts and breakage
  "Flooring": 1.10,       // 10% waste — standard
  "Hardwood": 1.12,       // 12% — directional grain, cuts
  "Drywall": 1.12,        // 12% — cuts around openings
  "Roofing": 1.10,        // 10% — standard overage
  "Framing": 1.12,        // 12% — cuts, waste at joints
  "Insulation": 1.08,     // 8% — minor waste
  "Concrete": 1.05,       // 5% — spillage, mix waste
  "Painting": 1.10,       // 10% — touch-up, cutting in
  "Siding": 1.10,         // 10% — J-channel, corner cuts
  "Trim": 1.15,           // 15% — miters, returns
  "Electrical": 1.10,     // 10% — wire overruns
  "Plumbing": 1.05,       // 5% — fittings, minor overruns
  "Default": 1.08,        // 8% general buffer
};

// ── Material escalation factor (2025 supply chain) ──────────────────────────
// Source: BuildXact 2025, FieldCamp 2025, general industry (4% material inflation)
export const MATERIAL_ESCALATION = 1.04;

/**
 * Get waste factor for a category.
 */
export function getWasteFactor(category: string): number {
  return WASTE_FACTORS[category] ?? WASTE_FACTORS["Default"];
}

// ── Scope Bundle Definitions ─────────────────────────────────────────────────

interface ScopeItem {
  costKeyword: string;
  category: string;
  quantityFn: (areaSF: number, perimLF: number) => number;
  unit: "SF" | "LF" | "EA";
  confidence: number;
  description?: string; // override description
  applyWaste?: boolean;
  applyEscalation?: boolean;
  isDemoItem?: boolean;
}

interface ScopeBundle {
  id: string;
  name: string;
  trigger: RegExp;
  items: ScopeItem[];
  isRemodel?: boolean; // adds demo items when true
}

const SCOPE_BUNDLES: ScopeBundle[] = [
  // ── ROOFING ──────────────────────────────────────────────────────────────
  {
    id: "roofing",
    name: "Roofing Replacement",
    trigger: /roof|shingle|soffit.*fascia|gutter.*replace/i,
    isRemodel: true,
    items: [
      // Core
      { costKeyword: "Asphalt shingles", category: "Roofing", quantityFn: (a) => a * 1.2, unit: "SF", confidence: 0.85, applyWaste: true },
      { costKeyword: "Underlayment", category: "Roofing", quantityFn: (a) => a * 1.2, unit: "SF", confidence: 0.88, applyWaste: true },
      { costKeyword: "Ice & water shield", category: "Roofing", quantityFn: (a) => Math.sqrt(a) * 6, unit: "SF", confidence: 0.80, description: "Ice & Water Shield (eaves + valleys)" },
      // Accessories — often missed (Xactimate checklist)
      { costKeyword: "Drip edge", category: "Roofing", quantityFn: (_a, p) => p > 0 ? p : Math.sqrt(_a) * 4 * 1.05, unit: "LF", confidence: 0.80 },
      { costKeyword: "Ridge cap", category: "Roofing", quantityFn: (a) => Math.sqrt(a) * 1.1, unit: "LF", confidence: 0.78 },
      { costKeyword: "Ridge vent", category: "Roofing", quantityFn: (a) => Math.sqrt(a) * 1.0, unit: "LF", confidence: 0.78 },
      { costKeyword: "Roof deck inspection", category: "Roofing", quantityFn: () => 1, unit: "EA", confidence: 0.95, description: "Roof Deck Inspection & Minor Repair Allowance" },
      // Tearoff demo
      { costKeyword: "Demo roofing tearoff", category: "Demolition", quantityFn: (a) => a * 1.2, unit: "SF", confidence: 0.90, isDemoItem: true },
    ],
  },

  // ── SIDING ───────────────────────────────────────────────────────────────
  {
    id: "siding",
    name: "Siding Replacement",
    trigger: /siding|hardie|fiber.?cement|clapboard|wood siding|vinyl siding/i,
    isRemodel: true,
    items: [
      { costKeyword: "Vinyl siding, standard", category: "Exterior", quantityFn: (a) => a, unit: "SF", confidence: 0.82, applyWaste: true, applyEscalation: true },
      { costKeyword: "Housewrap", category: "Exterior", quantityFn: (a) => a, unit: "SF", confidence: 0.90 },
      { costKeyword: "Corner trim", category: "Exterior", quantityFn: (_a, p) => (p > 0 ? p : Math.sqrt(_a) * 4) * 0.25, unit: "LF", confidence: 0.80, description: "Siding - Corner Trim" },
      { costKeyword: "J-channel and starter", category: "Exterior", quantityFn: (_a, p) => (p > 0 ? p : Math.sqrt(_a) * 4), unit: "LF", confidence: 0.82, description: "Siding - J-Channel & Starter Strip" },
      { costKeyword: "Exterior caulking", category: "Exterior", quantityFn: (_a, p) => (p > 0 ? p : Math.sqrt(_a) * 4), unit: "LF", confidence: 0.85, description: "Siding - Caulking (windows & doors)" },
      { costKeyword: "Window and door trim, exterior", category: "Exterior", quantityFn: (_a, p) => (p > 0 ? p : Math.sqrt(_a) * 4) * 0.4, unit: "LF", confidence: 0.75, description: "Exterior Window & Door Trim" },
      // Demo old siding
      { costKeyword: "Demo siding", category: "Demolition", quantityFn: (a) => a, unit: "SF", confidence: 0.88, isDemoItem: true },
    ],
  },

  // ── ROOFING + GUTTERS ────────────────────────────────────────────────────
  {
    id: "gutters",
    name: "Gutters & Drainage",
    trigger: /gutter|downspout|fascia/i,
    items: [
      { costKeyword: "Gutters and downspouts", category: "Exterior", quantityFn: (_a, p) => p > 0 ? p : Math.sqrt(_a) * 4, unit: "LF", confidence: 0.85 },
      { costKeyword: "Soffit and fascia", category: "Exterior", quantityFn: (_a, p) => p > 0 ? p * 0.5 : Math.sqrt(_a) * 2, unit: "LF", confidence: 0.78 },
      { costKeyword: "Gutter apron", category: "Roofing", quantityFn: (_a, p) => p > 0 ? p : Math.sqrt(_a) * 4, unit: "LF", confidence: 0.80, description: "Gutter Apron / Drip Cap" },
    ],
  },

  // ── KITCHEN REMODEL ───────────────────────────────────────────────────────
  {
    id: "kitchen",
    name: "Kitchen Remodel",
    trigger: /kitchen.*remodel|kitchen.*renovation|kitchen.*update|kitchen.*replace/i,
    isRemodel: true,
    items: [
      // Demolition first
      { costKeyword: "Demo cabinets", category: "Demolition", quantityFn: (_a, p) => p * 0.6, unit: "LF", confidence: 0.88, isDemoItem: true, description: "Demo - Existing Kitchen Cabinets" },
      { costKeyword: "Demo tile", category: "Demolition", quantityFn: (a) => a, unit: "SF", confidence: 0.82, isDemoItem: true, description: "Demo - Kitchen Floor Tile" },
      // New work
      { costKeyword: "Kitchen cabinets, mid-grade", category: "Cabinetry", quantityFn: (_a, p) => p * 0.6, unit: "LF", confidence: 0.80, applyEscalation: true },
      { costKeyword: "Granite countertop", category: "Countertops", quantityFn: (_a, p) => p * 0.6 * 2, unit: "SF", confidence: 0.78, applyEscalation: true },
      { costKeyword: "Tile backsplash", category: "Flooring", quantityFn: (_a, p) => p * 0.6 * 1.5, unit: "SF", confidence: 0.78, applyWaste: true, description: "Kitchen - Tile Backsplash" },
      { costKeyword: "Ceramic tile, standard", category: "Flooring", quantityFn: (a) => a, unit: "SF", confidence: 0.80, applyWaste: true, description: "Kitchen - Floor Tile" },
      // Plumbing
      { costKeyword: "Kitchen sink", category: "Plumbing", quantityFn: () => 1, unit: "EA", confidence: 0.90 },
      { costKeyword: "Kitchen faucet", category: "Plumbing", quantityFn: () => 1, unit: "EA", confidence: 0.90 },
      // Appliances
      { costKeyword: "Refrigerator", category: "Appliances", quantityFn: () => 1, unit: "EA", confidence: 0.85 },
      { costKeyword: "Range/oven", category: "Appliances", quantityFn: () => 1, unit: "EA", confidence: 0.85 },
      { costKeyword: "Dishwasher", category: "Appliances", quantityFn: () => 1, unit: "EA", confidence: 0.85 },
      { costKeyword: "Microwave", category: "Appliances", quantityFn: () => 1, unit: "EA", confidence: 0.82 },
      { costKeyword: "Range hood", category: "HVAC", quantityFn: () => 1, unit: "EA", confidence: 0.85, description: "Kitchen - Exhaust Hood" },
      // Painting
      { costKeyword: "Interior paint, walls", category: "Painting", quantityFn: (_a, p) => p * 9, unit: "SF", confidence: 0.80 },
    ],
  },

  // ── BATHROOM REMODEL ──────────────────────────────────────────────────────
  {
    id: "bathroom",
    name: "Bathroom Remodel",
    trigger: /bath.*remodel|bathroom.*renovation|bath.*update|master bath|guest bath/i,
    isRemodel: true,
    items: [
      // Demo first
      { costKeyword: "Demo bathroom fixtures", category: "Demolition", quantityFn: () => 1, unit: "EA", confidence: 0.92, isDemoItem: true, description: "Demo - Existing Bathroom Fixtures" },
      { costKeyword: "Demo tile", category: "Demolition", quantityFn: (a) => a * 3.5, unit: "SF", confidence: 0.85, isDemoItem: true, description: "Demo - Floor & Wall Tile" },
      // New fixtures
      { costKeyword: "Toilet, standard", category: "Plumbing", quantityFn: () => 1, unit: "EA", confidence: 0.92 },
      { costKeyword: "Bathroom vanity sink", category: "Plumbing", quantityFn: () => 1, unit: "EA", confidence: 0.90 },
      { costKeyword: "Bathroom faucet", category: "Plumbing", quantityFn: () => 1, unit: "EA", confidence: 0.90 },
      { costKeyword: "Bathtub, acrylic", category: "Plumbing", quantityFn: () => 1, unit: "EA", confidence: 0.85 },
      { costKeyword: "Bathroom exhaust fan", category: "HVAC", quantityFn: () => 1, unit: "EA", confidence: 0.90 },
      // Tile work
      { costKeyword: "Ceramic tile, standard", category: "Flooring", quantityFn: (a) => a, unit: "SF", confidence: 0.85, applyWaste: true, description: "Bath - Floor Tile" },
      { costKeyword: "Porcelain tile, mid-grade", category: "Flooring", quantityFn: (_a, p) => p * 5, unit: "SF", confidence: 0.80, applyWaste: true, description: "Bath - Wall Tile (shower/tub surround)" },
      // Moisture-resistant drywall
      { costKeyword: "Drywall, moisture-resistant", category: "Drywall", quantityFn: (_a, p) => p * 9 * 0.6, unit: "SF", confidence: 0.82 },
      // Vanity cabinet
      { costKeyword: "Bathroom vanity cabinet, 36", category: "Cabinetry", quantityFn: () => 1, unit: "EA", confidence: 0.80, description: "Bath - Vanity Cabinet (36\")" },
      // Accessories
      { costKeyword: "Mirror, bathroom", category: "Miscellaneous", quantityFn: () => 1, unit: "EA", confidence: 0.88 },
      { costKeyword: "Towel bar", category: "Miscellaneous", quantityFn: () => 1, unit: "EA", confidence: 0.90 },
      // Painting
      { costKeyword: "Interior paint, walls", category: "Painting", quantityFn: (_a, p) => p * 9, unit: "SF", confidence: 0.80 },
    ],
  },

  // ── FLOORING ─────────────────────────────────────────────────────────────
  {
    id: "flooring",
    name: "Flooring Replacement",
    trigger: /flooring.*replace|new floor|hardwood floor|vinyl.*floor|LVP|LVT|carpet.*replace|tile.*floor/i,
    isRemodel: true,
    items: [
      { costKeyword: "Demo flooring", category: "Demolition", quantityFn: (a) => a, unit: "SF", confidence: 0.90, isDemoItem: true },
      { costKeyword: "Luxury vinyl plank", category: "Flooring", quantityFn: (a) => a, unit: "SF", confidence: 0.85, applyWaste: true, applyEscalation: true },
      { costKeyword: "Underlayment, 1/4", category: "Flooring", quantityFn: (a) => a, unit: "SF", confidence: 0.88, description: "Flooring - Underlayment" },
      { costKeyword: "Baseboard, MDF", category: "Trim", quantityFn: (_a, p) => p, unit: "LF", confidence: 0.85, applyWaste: true, description: "Baseboard Trim (new flooring)" },
    ],
  },

  // ── EXTERIOR PAINT ───────────────────────────────────────────────────────
  {
    id: "exterior-paint",
    name: "Exterior Painting",
    trigger: /exterior.*paint|repaint.*exterior|exterior.*repaint/i,
    items: [
      { costKeyword: "Exterior primer coat", category: "Exterior", quantityFn: (a) => a, unit: "SF", confidence: 0.85, description: "Exterior - Primer Coat" },
      { costKeyword: "Exterior paint, walls", category: "Painting", quantityFn: (a) => a, unit: "SF", confidence: 0.88, applyWaste: true },
      { costKeyword: "Exterior caulking", category: "Exterior", quantityFn: (_a, p) => p > 0 ? p : Math.sqrt(_a) * 4, unit: "LF", confidence: 0.82, description: "Caulking before paint" },
      { costKeyword: "Primer coat (new drywall)", category: "Painting", quantityFn: (a) => a, unit: "SF", confidence: 0.78, description: "Touch-Up / Spot Priming" },
    ],
  },

  // ── INTERIOR PAINT ───────────────────────────────────────────────────────
  {
    id: "interior-paint",
    name: "Interior Painting",
    trigger: /interior.*paint|paint.*interior|repaint.*room|whole.*house.*paint/i,
    items: [
      { costKeyword: "Primer coat (new drywall)", category: "Painting", quantityFn: (a) => a, unit: "SF", confidence: 0.85, description: "Interior - Primer Coat" },
      { costKeyword: "Interior paint, walls", category: "Painting", quantityFn: (a) => a, unit: "SF", confidence: 0.90, applyWaste: true },
      { costKeyword: "Interior paint, ceilings", category: "Painting", quantityFn: (a) => a * 0.4, unit: "SF", confidence: 0.82 },
      { costKeyword: "Interior trim/baseboard paint", category: "Painting", quantityFn: (_a, p) => p > 0 ? p : Math.sqrt(_a) * 4, unit: "LF", confidence: 0.80 },
    ],
  },

  // ── DRYWALL ──────────────────────────────────────────────────────────────
  {
    id: "drywall",
    name: "Drywall Work",
    trigger: /drywall|sheetrock|gypsum board/i,
    items: [
      { costKeyword: "Drywall, 1/2\" standard", category: "Drywall", quantityFn: (a) => a, unit: "SF", confidence: 0.88, applyWaste: true },
      { costKeyword: "Taping, mudding, sanding", category: "Drywall", quantityFn: (a) => a, unit: "SF", confidence: 0.88, description: "Drywall - Tape, Mud, Sand (level 4)" },
      { costKeyword: "Texture, orange peel", category: "Drywall", quantityFn: (a) => a, unit: "SF", confidence: 0.75, description: "Drywall - Texture (match existing)" },
      { costKeyword: "Primer coat (new drywall)", category: "Painting", quantityFn: (a) => a, unit: "SF", confidence: 0.85, description: "Prime New Drywall" },
    ],
  },

  // ── CONCRETE / FLATWORK ──────────────────────────────────────────────────
  {
    id: "concrete",
    name: "Concrete / Flatwork",
    trigger: /concrete|flatwork|sidewalk|patio.*concrete|driveway.*concrete/i,
    items: [
      { costKeyword: "Flatwork / sidewalk", category: "Concrete", quantityFn: (a) => a, unit: "SF", confidence: 0.82, applyWaste: true, applyEscalation: true },
      { costKeyword: "Gravel base, 4", category: "Sitework", quantityFn: (a) => a, unit: "SF", confidence: 0.85, description: "Gravel Base (4\" compacted)" },
      { costKeyword: "Rebar, #4", category: "Concrete", quantityFn: (a) => a * 0.15, unit: "LF", confidence: 0.80, description: "Rebar Reinforcement" },
      { costKeyword: "Concrete footing", category: "Concrete", quantityFn: (_a, p) => p > 0 ? p : Math.sqrt(_a) * 4, unit: "LF", confidence: 0.72, description: "Edge/Perimeter Footing" },
    ],
  },

  // ── DECK ─────────────────────────────────────────────────────────────────
  {
    id: "deck",
    name: "Deck Construction",
    trigger: /deck|porch|balcony/i,
    items: [
      { costKeyword: "Deck, pressure-treated wood", category: "Miscellaneous", quantityFn: (a) => a, unit: "SF", confidence: 0.82, applyWaste: true, applyEscalation: true },
      { costKeyword: "Deck framing", category: "Framing", quantityFn: (a) => a, unit: "SF", confidence: 0.82 },
      { costKeyword: "Concrete pier, 12", category: "Concrete", quantityFn: (a) => Math.ceil(a / 64), unit: "EA", confidence: 0.78, description: "Deck - Concrete Footings/Piers" },
      { costKeyword: "Stair railing, wood", category: "Miscellaneous", quantityFn: (_a, p) => p > 0 ? p * 0.25 : 16, unit: "LF", confidence: 0.72, description: "Deck - Railing" },
      { costKeyword: "Pressure-treated wood", category: "Framing", quantityFn: (_a, p) => p > 0 ? p : Math.sqrt(_a) * 4, unit: "LF", confidence: 0.75, description: "Deck - Ledger & Rim Joists" },
    ],
  },
];

// ── O&P (Overhead & Profit) Engine ──────────────────────────────────────────

/**
 * Xactimate-standard O&P breakdown:
 * - 10% Overhead: office, admin, estimating, insurance overhead
 * - 10% Profit: contractor profit margin
 * Total: 20% of labor+material subtotal (separate from GC markup)
 *
 * Source: Xactimate standard, insurance restoration industry, Reddit r/xactimate
 */
export function generateOandP(tradeSubtotal: number): LineItem[] {
  if (tradeSubtotal <= 0) return [];

  const overhead = tradeSubtotal * 0.10;
  const profit = tradeSubtotal * 0.10;

  return [
    {
      id: uuidv4(),
      category: "Overhead & Profit",
      description: "Contractor Overhead (10% of trade cost)",
      quantity: 1,
      unit: "LS",
      unitCost: Math.round(overhead * 100) / 100,
      totalCost: Math.round(overhead * 100) / 100,
      confidence: 1.0,
      source: "ai",
    },
    {
      id: uuidv4(),
      category: "Overhead & Profit",
      description: "Contractor Profit (10% of trade cost)",
      quantity: 1,
      unit: "LS",
      unitCost: Math.round(profit * 100) / 100,
      totalCost: Math.round(profit * 100) / 100,
      confidence: 1.0,
      source: "ai",
    },
  ];
}

// ── Main: Run Scope Completeness Check ──────────────────────────────────────

/**
 * Given a list of detected scope descriptions (from photo trade_scopes or
 * spec keywords), return additional line items that MUST be included
 * based on trade bundle rules.
 *
 * Avoids duplicates by checking against existing line item descriptions.
 */
export function runScopeCompleteness(
  detectedScopes: string[],
  areaSF: number,
  perimLF: number,
  location: string,
  existingDescriptions: Set<string>,
  includeDemo: boolean = true
): LineItem[] {
  const addedItems: LineItem[] = [];
  const triggeredBundles = new Set<string>();

  for (const scope of detectedScopes) {
    for (const bundle of SCOPE_BUNDLES) {
      if (triggeredBundles.has(bundle.id)) continue;
      if (!bundle.trigger.test(scope)) continue;

      triggeredBundles.add(bundle.id);

      for (const item of bundle.items) {
        // Skip demo items if not requested
        if (item.isDemoItem && !includeDemo) continue;

        const costItem = searchCostItems(item.costKeyword)[0];
        if (!costItem) continue;

        const qty = item.quantityFn(areaSF, perimLF);
        if (qty <= 0) continue;

        // Apply waste factor
        const wasteAdjustedQty = item.applyWaste
          ? qty * getWasteFactor(item.category)
          : qty;

        // Apply regional adjustment + escalation
        let unitCost = applyRegionalAdjustment(costItem.totalCost, location);
        if (item.applyEscalation) {
          unitCost = unitCost * MATERIAL_ESCALATION;
        }

        const totalCost = wasteAdjustedQty * unitCost;
        const description = item.description ?? `${bundle.name} - ${costItem.description}`;

        // Skip if similar item already in estimate
        if (existingDescriptions.has(description.toLowerCase())) continue;

        addedItems.push({
          id: uuidv4(),
          category: item.category,
          description,
          quantity: Math.round(wasteAdjustedQty * 100) / 100,
          unit: item.unit,
          unitCost: Math.round(unitCost * 100) / 100,
          totalCost: Math.round(totalCost * 100) / 100,
          confidence: item.confidence,
          source: "ai",
        });

        existingDescriptions.add(description.toLowerCase());
      }
    }
  }

  return addedItems;
}

/**
 * Apply waste factor to an existing quantity for a given category.
 * Used in estimate-engine.ts to adjust material quantities.
 */
export function applyWasteFactor(quantity: number, category: string): number {
  return quantity * getWasteFactor(category);
}

/**
 * Apply 2025 material escalation factor to a unit cost.
 */
export function applyMaterialEscalation(unitCost: number): number {
  return unitCost * MATERIAL_ESCALATION;
}
