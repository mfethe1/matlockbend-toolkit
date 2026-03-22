/**
 * Cost Engine
 * Takes extracted blueprint data and generates a priced estimate
 * using construction cost database lookups.
 *
 * Phase 1: Hardcoded cost data for residential construction
 * Phase 2: Supabase cost_items table lookup
 * Phase 3: Regional pricing adjustments
 */

import { type ExtractedRoom, type BlueprintExtraction } from "./blueprint-extractor";
import { adjustCostForLocality, getLocalityMultiplier } from "./market-data";

export interface LineItem {
  id: string;
  category: string;
  description: string;
  quantity: number;
  unit: string;
  unitCost: number;
  totalCost: number;
  confidence: number;
  source: "ai" | "manual" | "calculated";
}

export interface EstimateResult {
  lineItems: LineItem[];
  subtotal: number;
  overhead: number; // 10% default
  profit: number; // 10% default
  total: number;
  region?: string;
  localityMultiplier?: number;
}

export interface EstimateOptions {
  region?: string;
  state?: string;
}

/**
 * Embedded cost database — Phase 1 MVP
 * Source: US national averages (RSMeans-style), residential 2024-2025
 * These get replaced by Supabase cost_items table in Phase 2
 */
const COST_DB: Record<string, { unit: string; cost: number; description: string }> = {
  // Foundation
  "foundation_slab": { unit: "sqft", cost: 6.50, description: "Concrete slab on grade (4\" thick)" },
  "foundation_footer": { unit: "lf", cost: 28.00, description: "Concrete footer (24\"x12\")" },

  // Framing
  "framing_floor": { unit: "sqft", cost: 8.00, description: "Floor framing (2x10 joists, 16\" OC)" },
  "framing_walls_ext": { unit: "lf", cost: 18.00, description: "Exterior wall framing (2x6, 16\" OC)" },
  "framing_walls_int": { unit: "lf", cost: 12.00, description: "Interior wall framing (2x4, 16\" OC)" },
  "framing_roof": { unit: "sqft", cost: 7.50, description: "Roof framing (trusses, 24\" OC)" },

  // Exterior
  "roofing_shingles": { unit: "sqft", cost: 4.50, description: "Asphalt shingles (30-year)" },
  "siding_vinyl": { unit: "sqft", cost: 5.00, description: "Vinyl siding installed" },
  "windows_standard": { unit: "ea", cost: 450.00, description: "Double-hung vinyl window (std size)" },
  "ext_door_entry": { unit: "ea", cost: 1200.00, description: "Exterior entry door (fiberglass)" },
  "ext_door_sliding": { unit: "ea", cost: 1800.00, description: "Sliding glass door" },
  "garage_door": { unit: "ea", cost: 1500.00, description: "Garage door (16x7, insulated)" },

  // Interior
  "drywall": { unit: "sqft", cost: 2.50, description: "Drywall (1/2\", hung, taped, finished)" },
  "int_door": { unit: "ea", cost: 350.00, description: "Interior door (hollow core, pre-hung)" },
  "trim_base": { unit: "lf", cost: 4.50, description: "Baseboard trim (3.5\" MDF)" },
  "trim_crown": { unit: "lf", cost: 6.00, description: "Crown molding (3.5\" MDF)" },
  "paint_interior": { unit: "sqft", cost: 2.00, description: "Interior paint (2 coats, walls + ceiling)" },

  // Flooring
  "flooring_hardwood": { unit: "sqft", cost: 10.00, description: "Hardwood flooring (oak, installed)" },
  "flooring_tile": { unit: "sqft", cost: 12.00, description: "Ceramic tile (installed)" },
  "flooring_carpet": { unit: "sqft", cost: 5.00, description: "Carpet (mid-grade, installed)" },
  "flooring_vinyl": { unit: "sqft", cost: 4.50, description: "Luxury vinyl plank (installed)" },

  // Kitchen
  "kitchen_cabinets": { unit: "lf", cost: 250.00, description: "Kitchen cabinets (mid-grade)" },
  "kitchen_countertop": { unit: "lf", cost: 75.00, description: "Granite countertop (installed)" },
  "kitchen_appliances": { unit: "ea", cost: 4500.00, description: "Appliance package (mid-grade)" },

  // Bathroom
  "bathroom_full": { unit: "ea", cost: 8000.00, description: "Full bathroom (fixtures + tile + vanity)" },
  "bathroom_half": { unit: "ea", cost: 4500.00, description: "Half bathroom (toilet + vanity)" },

  // MEP (Mechanical, Electrical, Plumbing)
  "electrical_rough": { unit: "sqft", cost: 5.00, description: "Electrical rough-in (per sqft)" },
  "electrical_fixtures": { unit: "ea", cost: 150.00, description: "Light fixture (standard)" },
  "plumbing_rough": { unit: "sqft", cost: 6.00, description: "Plumbing rough-in (per sqft)" },
  "hvac_system": { unit: "sqft", cost: 8.00, description: "HVAC system (central air + furnace)" },

  // Site work
  "excavation": { unit: "sqft", cost: 2.50, description: "Site excavation and grading" },
  "driveway_concrete": { unit: "sqft", cost: 8.00, description: "Concrete driveway" },
  "landscaping_basic": { unit: "sqft", cost: 2.00, description: "Basic landscaping (seed + grade)" },
};

/**
 * Generate a full estimate from blueprint extraction data
 */
export function generateEstimate(extraction: BlueprintExtraction, options?: EstimateOptions): EstimateResult {
  const locality = getLocalityMultiplier(options?.region, options?.state);
  const lineItems: LineItem[] = [];
  let idCounter = 1;

  const totalSqft = extraction.total_sqft;
  const stories = extraction.stories;
  const rooms = extraction.rooms;

  // Helper to add a line item
  const addItem = (
    category: string,
    costKey: string,
    quantity: number,
    confidence: number = 0.8
  ) => {
    const costEntry = COST_DB[costKey];
    if (!costEntry || quantity <= 0) return;
    // Determine cost category for locality adjustment
    const costCategory = ["labor", "electrical", "plumbing", "hvac"].some(k => costKey.includes(k))
      ? "labor" as const
      : ["flooring", "siding", "roofing", "window", "door", "cabinet", "counter", "appliance"].some(k => costKey.includes(k))
      ? "material" as const
      : "mixed" as const;
    const adjustedCost = adjustCostForLocality(costEntry.cost, costCategory, options?.region, options?.state);
    lineItems.push({
      id: `item-${idCounter++}`,
      category,
      description: costEntry.description,
      quantity: Math.round(quantity * 100) / 100,
      unit: costEntry.unit,
      unitCost: Math.round(adjustedCost * 100) / 100,
      totalCost: Math.round(quantity * adjustedCost * 100) / 100,
      confidence,
      source: "calculated",
    });
  };

  // ── Foundation ──
  addItem("Foundation", "foundation_slab", totalSqft / stories);
  const perimeterFt = Math.sqrt(totalSqft / stories) * 4; // rough perimeter estimate
  addItem("Foundation", "foundation_footer", perimeterFt);

  // ── Framing ──
  addItem("Framing", "framing_floor", totalSqft);
  addItem("Framing", "framing_walls_ext", perimeterFt * stories);
  // Interior walls: rough estimate based on room count
  const intWallLf = rooms.length * 20; // ~20 lf per room average
  addItem("Framing", "framing_walls_int", intWallLf, 0.6);
  addItem("Framing", "framing_roof", totalSqft / stories * 1.15); // 15% pitch factor

  // ── Exterior ──
  addItem("Exterior", "roofing_shingles", totalSqft / stories * 1.15);
  const extWallSqft = perimeterFt * 9 * stories; // 9ft walls
  addItem("Exterior", "siding_vinyl", extWallSqft);

  // Windows and doors from extraction
  const totalWindows = rooms.reduce((sum, r) => sum + r.windows, 0);
  const totalIntDoors = rooms.reduce((sum, r) => sum + r.doors, 0);
  addItem("Exterior", "windows_standard", totalWindows);
  addItem("Exterior", "ext_door_entry", 2); // front + back
  const hasGarage = rooms.some((r) => r.type === "garage");
  if (hasGarage) addItem("Exterior", "garage_door", 1);

  // ── Interior ──
  // Drywall: all walls + ceilings
  const totalWallArea = (perimeterFt * stories + intWallLf * 2) * 9; // both sides of int walls
  const ceilingArea = totalSqft;
  addItem("Interior", "drywall", totalWallArea + ceilingArea, 0.7);
  addItem("Interior", "int_door", totalIntDoors);
  addItem("Interior", "trim_base", perimeterFt + intWallLf * 2);
  addItem("Interior", "paint_interior", totalWallArea + ceilingArea);

  // ── Flooring ──
  const bedrooms = rooms.filter((r) => r.type === "bedroom");
  const bathrooms = rooms.filter((r) => r.type === "bathroom");
  const livingAreas = rooms.filter((r) =>
    ["living", "dining", "entry", "hallway", "office"].includes(r.type)
  );
  const kitchen = rooms.filter((r) => r.type === "kitchen");

  addItem("Flooring", "flooring_carpet", bedrooms.reduce((s, r) => s + r.area_sqft, 0));
  addItem("Flooring", "flooring_tile", bathrooms.reduce((s, r) => s + r.area_sqft, 0));
  addItem("Flooring", "flooring_hardwood", livingAreas.reduce((s, r) => s + r.area_sqft, 0));
  addItem("Flooring", "flooring_tile", kitchen.reduce((s, r) => s + r.area_sqft, 0));

  // ── Kitchen ──
  if (kitchen.length > 0) {
    const kitchenPerimeter = Math.sqrt(kitchen[0].area_sqft) * 4 * 0.6; // 60% cabinet coverage
    addItem("Kitchen", "kitchen_cabinets", kitchenPerimeter);
    addItem("Kitchen", "kitchen_countertop", kitchenPerimeter);
    addItem("Kitchen", "kitchen_appliances", 1);
  }

  // ── Bathrooms ──
  const fullBaths = bathrooms.filter((r) => r.area_sqft >= 40);
  const halfBaths = bathrooms.filter((r) => r.area_sqft < 40);
  addItem("Bathroom", "bathroom_full", fullBaths.length);
  addItem("Bathroom", "bathroom_half", halfBaths.length);

  // ── MEP ──
  addItem("Electrical", "electrical_rough", totalSqft);
  addItem("Electrical", "electrical_fixtures", rooms.length * 2); // avg 2 fixtures/room
  addItem("Plumbing", "plumbing_rough", totalSqft);
  addItem("HVAC", "hvac_system", totalSqft);

  // ── Site Work ──
  addItem("Site Work", "excavation", totalSqft / stories);
  addItem("Site Work", "driveway_concrete", 400); // standard 2-car driveway
  addItem("Site Work", "landscaping_basic", totalSqft * 0.5);

  // ── Totals ──
  const subtotal = lineItems.reduce((sum, item) => sum + item.totalCost, 0);
  const overhead = Math.round(subtotal * 0.1 * 100) / 100;
  const profit = Math.round(subtotal * 0.1 * 100) / 100;
  const total = Math.round((subtotal + overhead + profit) * 100) / 100;

  return { lineItems, subtotal, overhead, profit, total, region: locality.region, localityMultiplier: locality.overallMultiplier };
}
