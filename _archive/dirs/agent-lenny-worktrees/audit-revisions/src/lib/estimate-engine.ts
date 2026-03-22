/**
 * Estimate Engine - Converts extraction to detailed cost estimate
 */

import {
  costDatabase,
  searchCostItems,
  applyRegionalAdjustment,
  type CostItem,
} from "./cost-database";
import type { ExtractionResult, ExtractedRoom } from "./extraction";
import type { Estimate, Room, LineItem } from "@/types/estimate";
import { validateEstimate } from "./line-item-validator";
import { v4 as uuidv4 } from "uuid";

/**
 * Categorize a line item based on description and cost DB matches.
 */
function categorizeCivilItem(description: string, dbMatches: CostItem[]): string {
  if (dbMatches.length > 0) return dbMatches[0].category;

  const desc = description.toLowerCase();
  if (/sewer|sanitary|manhole|sewer lateral|cleanout|cctv/i.test(desc)) return "Sanitary Sewer";
  if (/storm|drain|catch basin|inlet|detention|headwall|riprap|culvert/i.test(desc)) return "Storm Sewer";
  if (/water main|hydrant|gate valve|water service|meter pit|dip/i.test(desc)) return "Water Main";
  if (/road|paving|asphalt|curb|gutter|sidewalk|ada ramp|striping|subgrade|aggregate base/i.test(desc)) return "Roads & Paving";
  if (/excavat|grading|fill|earthwork|cut|topsoil|dewater|rock/i.test(desc)) return "Earthwork";
  if (/erosion|silt fence|sediment|swppp|hydroseed|blanket|check dam/i.test(desc)) return "Erosion Control";
  if (/tree.*plant|shrub|sod|mulch|landscap|irrigat/i.test(desc)) return "Landscaping";
  if (/street light|conduit.*underground|pull box|transformer|electrical.*site/i.test(desc)) return "Site Electrical";
  if (/gas main|telecom|duct bank|handhole/i.test(desc)) return "Utilities";
  if (/demolition|removal|tree.*remov/i.test(desc)) return "Demolition";
  if (/mobiliz|survey|testing|bond|insurance|project manage|temp.*facil/i.test(desc)) return "General Conditions";
  if (/concrete|footing|foundation|slab|flatwork/i.test(desc)) return "Concrete";
  if (/framing|joist|truss|sheathing/i.test(desc)) return "Framing";
  if (/roof|shingle|membrane|flashing/i.test(desc)) return "Roofing";
  if (/drywall|gypsum/i.test(desc)) return "Drywall";
  if (/paint|primer|stain/i.test(desc)) return "Painting";
  if (/floor|carpet|tile|vinyl|hardwood/i.test(desc)) return "Flooring";
  if (/plumb|toilet|sink|faucet|water heater|shower/i.test(desc)) return "Plumbing";
  if (/electr|outlet|switch|panel|wiring|circuit/i.test(desc)) return "Electrical";
  if (/hvac|furnace|air cond|duct|thermostat/i.test(desc)) return "HVAC";
  return "Miscellaneous";
}

interface EstimateOptions {
  markup: number; // percentage (e.g., 20 for 20%)
  location: string; // e.g., "National Average", "New York, NY"
}

function sanitizeProjectNameCandidate(value?: string | null): string {
  return (value || "")
    .replace(/\s+/g, " ")
    .trim()
    .replace(/^['"“”‘’]+|['"“”‘’]+$/g, "");
}

function looksLikeCleanProjectName(value: string): boolean {
  if (!value) return false;
  if (value.length > 80) return false;
  if (/^doc\s*\d+\s*:/i.test(value)) return false;
  if (/^page-?\d+\s*:/i.test(value)) return false;
  if (value.includes("|")) return false;
  if (/\b(doc\s*\d+|visible|elevations|notes|sheet|quantity takeoff)\b/i.test(value)) return false;
  return true;
}

function truncateWithEllipsis(value: string, maxLength: number): string {
  if (value.length <= maxLength) return value;
  return `${value.slice(0, Math.max(0, maxLength - 3)).trim()}...`;
}

/**
 * Derive a display-safe project name from extraction output.
 */
export function deriveProjectName(extraction: ExtractionResult): string {
  const hint = sanitizeProjectNameCandidate(extraction.project_name_hint);
  if (looksLikeCleanProjectName(hint)) return hint;

  const dimensions = sanitizeProjectNameCandidate(extraction.overall_dimensions);
  if (!dimensions) return "Untitled Project";

  if (looksLikeCleanProjectName(dimensions)) return dimensions;

  const quotedMatch = dimensions.match(/(?:project\s*(?:name)?\s*[:\-]?\s*)?['"“”‘’]([^'"“”‘’]{2,80})['"“”‘’]/i);
  if (quotedMatch) {
    const quoted = sanitizeProjectNameCandidate(quotedMatch[1]);
    if (looksLikeCleanProjectName(quoted) || quoted.length > 0) {
      return truncateWithEllipsis(quoted, 60);
    }
  }

  const namedReferenceMatch = dimensions.match(/\b(?:project|for|at|phase)\s+([A-Z][A-Za-z0-9&.\- ]{2,80})/);
  if (namedReferenceMatch) {
    const namedRef = sanitizeProjectNameCandidate(namedReferenceMatch[1]);
    if (namedRef.length > 0) {
      return truncateWithEllipsis(namedRef, 60);
    }
  }

  const firstMeaningfulPhrase = dimensions
    .split(/[|.;\n]/)
    .map((part) => sanitizeProjectNameCandidate(part.replace(/^doc\s*\d+\s*:\s*/i, "")))
    .find((part) => part.length >= 3);

  if (firstMeaningfulPhrase) {
    return truncateWithEllipsis(firstMeaningfulPhrase, 60);
  }

  return "Untitled Project";
}

/**
 * Generate a complete estimate from extraction data.
 */
export function generateEstimate(
  extraction: ExtractionResult,
  options: EstimateOptions
): Estimate {
  const rooms: Room[] = extraction.rooms.map((r) => ({
    id: uuidv4(),
    name: r.name,
    area: r.area_sf,
    perimeter: r.perimeter_lf,
    doors: r.doors,
    windows: r.windows,
  }));

  const lineItems: LineItem[] = [];

  // If extraction has AI-extracted line_items (commercial/civil/voice), use them directly
  if (extraction.line_items && extraction.line_items.length > 0) {
    for (const item of extraction.line_items) {
      const desc = item.description || "Unknown item";
      const qty = item.quantity || 1;
      const unit = item.unit || "LS";
      
      // Try cost DB first, fall back to AI-provided unit_price_estimate
      const dbMatches = searchCostItems(desc);
      let unitCost = item.unit_price_estimate || 0;
      let confidence = (item.confidence || 70) / 100;
      let costSource = "ai-estimate";
      
      if (dbMatches.length > 0) {
        const dbItem = dbMatches[0];
        const dbCostRaw = dbItem.totalCost;
        const dbCost = applyRegionalAdjustment(dbCostRaw, options.location);
        // Use DB price if available and AI price is missing, otherwise prefer AI price
        if (!unitCost || unitCost === 0) {
          unitCost = dbCost;
          costSource = "cost-db";
          confidence = 0.85;
        } else {
          // If both exist, blend them for better accuracy
          // Weight AI price at 60%, DB at 40% since AI has project context
          unitCost = unitCost * 0.6 + dbCost * 0.4;
          costSource = "blended";
          confidence = 0.80;
        }
      }
      
      const totalCost = qty * unitCost;
      
      lineItems.push({
        id: uuidv4(),
        description: desc,
        quantity: qty,
        unit,
        unitCost: Math.round(unitCost * 100) / 100,
        totalCost: Math.round(totalCost * 100) / 100,
        confidence,
        category: categorizeCivilItem(desc, dbMatches),
        costCode: dbMatches.length > 0 ? dbMatches[0].id : "",
        source: costSource as LineItem["source"],
        notes: item.source_note || "",
      });
    }
  } else {
    // Residential path: generate from rooms
    for (const room of extraction.rooms) {
      lineItems.push(...generateRoomLineItems(room, options.location));
    }
  }

  // Add global/house-wide items ONLY for residential projects with rooms and no AI line items
  const isCivil = extraction.project_domain === "civil" || extraction.project_domain === "commercial";
  const hasAILineItems = extraction.line_items && extraction.line_items.length > 0;
  if (extraction.rooms.length > 0 && !isCivil && !hasAILineItems) {
    lineItems.push(...generateGlobalLineItems(extraction, options.location));
  }

  applyBenchmarkCalibration(lineItems, extraction, options.location)
  applyCategoryAnomalyFlags(lineItems)
  applyExclusionRules(lineItems, extraction)
  applySyntheticAudit(lineItems)
  applyRiskContingency(lineItems)

  // ── Contextual Validation (domain, environment, engineering feasibility) ──
  // This is where we catch "drywall in a pond" and other domain/logic errors.
  // Use project_name_hint first; fall back to overall_dimensions only if short enough to be a real name.
  // The overall_dimensions field can contain multi-doc concatenated descriptions which are NOT suitable as project names.
  const rawName = extraction.project_name_hint
    || (extraction.overall_dimensions && extraction.overall_dimensions.length <= 80
        ? extraction.overall_dimensions
        : undefined)
    || "Untitled Project";
  const projectName = rawName.length > 100 ? rawName.slice(0, 97) + "..." : rawName;
  const validatedItems = validateEstimate(lineItems, extraction, projectName);
  lineItems.splice(0, lineItems.length, ...validatedItems);

  // Calculate totals and confidence
  const subtotal = lineItems.reduce((sum, item) => sum + item.totalCost, 0);
  
  // Weighted confidence based on cost contribution
  const weightedConfidenceSum = lineItems.reduce(
    (sum, item) => sum + item.confidence * item.totalCost,
    0
  );
  const overallConfidence = subtotal > 0 ? weightedConfidenceSum / subtotal : 0;

  // Calculate range based on individual item confidence
  // Lower confidence = wider range
  let rangeSum = 0;
  lineItems.forEach((item) => {
    // Basic heuristic: 100% confidence = 0% variance, 0% confidence = 50% variance
    const variance = (1 - item.confidence) * 0.5;
    rangeSum += item.totalCost * variance;
  });

  const lowRangeRaw = subtotal - rangeSum;
  const highRangeRaw = subtotal + rangeSum;

  const markupAmount = subtotal * (options.markup / 100);
  const total = subtotal + markupAmount;
  
  // Apply markup to ranges
  const lowRangeTotal = lowRangeRaw * (1 + options.markup / 100);
  const highRangeTotal = highRangeRaw * (1 + options.markup / 100);

  // Build lots from extraction
  const lots = (extraction.lots ?? []).map((lot) => ({
    id: `lot-${lot.name.toLowerCase().replace(/[^a-z0-9]+/g, "-")}`,
    name: lot.name,
    area: lot.area_sf ?? 7500,
    lotType: (lot.lot_type ?? "residential") as "residential" | "commercial" | "open_space" | "utility" | "road_row",
    polygon: lot.polygon,
    notes: lot.notes,
  }));

  // If extraction says there are more lots than we extracted, generate placeholders
  const totalLotCount = extraction.total_lot_count ?? lots.length;
  if (totalLotCount > lots.length && totalLotCount <= 200) {
    const avgArea = lots.length > 0
      ? lots.reduce((s, l) => s + l.area, 0) / lots.length
      : 7500;
    for (let i = lots.length + 1; i <= totalLotCount; i++) {
      lots.push({
        id: `lot-${i}`,
        name: `Lot ${i}`,
        area: avgArea,
        lotType: "residential" as const,
        polygon: undefined,
        notes: "Auto-generated from lot count",
      });
    }
  }

  return {
    id: uuidv4(),
    projectName,
    createdAt: new Date().toISOString(),
    status: "review",
    rooms,
    lots: lots.length > 0 ? lots : undefined,
    totalLotCount: totalLotCount > 0 ? totalLotCount : undefined,
    lineItems,
    subtotal: Math.round(subtotal * 100) / 100,
    markup: options.markup,
    total: Math.round(total * 100) / 100,
    confidence: Math.round(overallConfidence * 100) / 100,
    lowRange: Math.round(lowRangeTotal * 100) / 100,
    highRange: Math.round(highRangeTotal * 100) / 100,
    blueprintUrl: "",
  };
}

/**
 * Generate line items for a single room.
 */
function generateRoomLineItems(
  room: ExtractedRoom,
  location: string
): LineItem[] {
  const items: LineItem[] = [];
  const { name, area_sf, perimeter_lf, doors, windows, room_type } = room;

  // Flooring
  const floorType = getFloorType(room_type);
  const floorCost = getCostByDescription(floorType);
  if (floorCost) {
    items.push(
      createLineItem(
        `${name} - ${floorType}`,
        "Flooring",
        area_sf,
        "SF",
        floorCost,
        location,
        0.92
      )
    );
  }

  // Drywall (walls + ceiling)
  const ceilingHeight = 8; // standard
  const wallArea = perimeter_lf * ceilingHeight;
  const totalDrywallArea = (wallArea + area_sf) * 1.15; // 15% waste factor
  const drywallCost = getCostByDescription("Drywall, 1/2\" standard");
  const tapingCost = getCostByDescription("Taping, mudding, sanding");
  if (drywallCost) {
    items.push(
      createLineItem(
        `${name} - Drywall`,
        "Drywall",
        totalDrywallArea,
        "SF",
        drywallCost,
        location,
        0.95
      )
    );
  }
  if (tapingCost) {
    items.push(
      createLineItem(
        `${name} - Drywall Finishing`,
        "Drywall",
        totalDrywallArea,
        "SF",
        tapingCost,
        location,
        0.93
      )
    );
  }

  // Framing
  const framingCost = getCostByDescription("2×4 wall framing");
  if (framingCost) {
    items.push(
      createLineItem(
        `${name} - Wall Framing`,
        "Framing",
        perimeter_lf,
        "LF",
        framingCost,
        location,
        0.9
      )
    );
  }

  // Paint (walls + ceiling)
  const wallPaintCost = getCostByDescription("Interior paint, walls");
  const ceilingPaintCost = getCostByDescription("Interior paint, ceilings");
  if (wallPaintCost) {
    items.push(
      createLineItem(
        `${name} - Wall Paint`,
        "Painting",
        wallArea,
        "SF",
        wallPaintCost,
        location,
        0.88
      )
    );
  }
  if (ceilingPaintCost) {
    items.push(
      createLineItem(
        `${name} - Ceiling Paint`,
        "Painting",
        area_sf,
        "SF",
        ceilingPaintCost,
        location,
        0.88
      )
    );
  }

  // Baseboard trim
  const baseboardCost = getCostByDescription("Baseboard, MDF");
  if (baseboardCost) {
    items.push(
      createLineItem(
        `${name} - Baseboard`,
        "Trim",
        perimeter_lf,
        "LF",
        baseboardCost,
        location,
        0.9
      )
    );
  }

  // Electrical outlets
  const outletCount = getOutletCount(room_type);
  const outletCost = getCostByDescription("Duplex outlet");
  if (outletCost && outletCount > 0) {
    items.push(
      createLineItem(
        `${name} - Electrical Outlets`,
        "Electrical",
        outletCount,
        "EA",
        outletCost,
        location,
        0.85
      )
    );
  }

  // Plumbing fixtures (if kitchen or bath)
  if (room_type === "kitchen") {
    items.push(...getKitchenPlumbing(name, location));
  } else if (room_type === "bathroom") {
    items.push(...getBathroomPlumbing(name, location));
  }

  // Doors
  if (doors > 0) {
    const doorCost = getCostByDescription("Interior door, hollow core");
    if (doorCost) {
      items.push(
        createLineItem(
          `${name} - Interior Doors`,
          "Doors",
          doors,
          "EA",
          doorCost,
          location,
          0.9
        )
      );
    }
  }

  // Windows
  if (windows > 0) {
    const windowCost = getCostByDescription("Vinyl window, double-hung");
    if (windowCost) {
      items.push(
        createLineItem(
          `${name} - Windows`,
          "Windows",
          windows,
          "EA",
          windowCost,
          location,
          0.85
        )
      );
    }
  }

  return items;
}

/**
 * Generate global/house-wide line items.
 */
function generateGlobalLineItems(
  extraction: ExtractionResult,
  location: string
): LineItem[] {
  const items: LineItem[] = [];
  const totalSF = extraction.rooms.reduce((sum, r) => sum + r.area_sf, 0);

  // HVAC system
  const furnaceCost = getCostByDescription("Furnace, gas");
  const acCost = getCostByDescription("AC condenser, 3 ton");
  if (furnaceCost) {
    items.push(
      createLineItem(
        "HVAC - Furnace",
        "HVAC",
        1,
        "EA",
        furnaceCost,
        location,
        0.8
      )
    );
  }
  if (acCost) {
    items.push(
      createLineItem(
        "HVAC - Air Conditioner",
        "HVAC",
        1,
        "EA",
        acCost,
        location,
        0.8
      )
    );
  }

  // Ductwork (estimate based on SF)
  const ductworkCost = getCostByDescription("Ductwork, flex");
  if (ductworkCost) {
    const ductLF = totalSF * 0.3; // rough estimate
    items.push(
      createLineItem(
        "HVAC - Ductwork",
        "HVAC",
        ductLF,
        "LF",
        ductworkCost,
        location,
        0.75
      )
    );
  }

  // Water heater
  const waterHeaterCost = getCostByDescription("Water heater, 50 gal");
  if (waterHeaterCost) {
    items.push(
      createLineItem(
        "Water Heater",
        "Plumbing",
        1,
        "EA",
        waterHeaterCost,
        location,
        0.9
      )
    );
  }

  // Breaker panel
  const panelCost = getCostByDescription("Breaker panel, 200A");
  if (panelCost) {
    items.push(
      createLineItem(
        "Electrical Panel",
        "Electrical",
        1,
        "EA",
        panelCost,
        location,
        0.9
      )
    );
  }

  // Roofing (assume simple gable)
  const roofSF = totalSF * 1.2; // roof is ~20% larger than footprint
  const roofingCost = getCostByDescription("Asphalt shingles");
  if (roofingCost) {
    items.push(
      createLineItem(
        "Roofing - Shingles",
        "Roofing",
        roofSF,
        "SF",
        roofingCost,
        location,
        0.85
      )
    );
  }

  // Foundation (slab on grade)
  const foundationCost = getCostByDescription("Slab on grade");
  if (foundationCost) {
    items.push(
      createLineItem(
        "Foundation - Slab",
        "Concrete",
        totalSF,
        "SF",
        foundationCost,
        location,
        0.88
      )
    );
  }

  // Permits
  const permitCost = getCostByDescription("Permit fees");
  if (permitCost) {
    items.push(
      createLineItem("Permits", "Miscellaneous", 1, "EA", permitCost, location, 1.0)
    );
  }

  // Cleanup
  const cleanupCost = getCostByDescription("Final clean");
  if (cleanupCost) {
    items.push(
      createLineItem(
        "Final Cleanup",
        "Miscellaneous",
        totalSF,
        "SF",
        cleanupCost,
        location,
        0.95
      )
    );
  }

  return items;
}

/**
 * Helper: Determine floor type based on room type.
 */
function getFloorType(roomType: string): string {
  switch (roomType) {
    case "kitchen":
    case "bathroom":
      return "Ceramic tile, standard";
    case "bedroom":
    case "living":
      return "Hardwood, oak";
    default:
      return "Luxury vinyl plank";
  }
}

/**
 * Helper: Determine outlet count based on room type.
 */
function getOutletCount(roomType: string): number {
  switch (roomType) {
    case "kitchen":
      return 8;
    case "bathroom":
      return 4;
    case "bedroom":
      return 4;
    case "living":
      return 6;
    default:
      return 2;
  }
}

/**
 * Helper: Get kitchen plumbing fixtures.
 */
function getKitchenPlumbing(roomName: string, location: string): LineItem[] {
  const items: LineItem[] = [];

  const sinkCost = getCostByDescription("Kitchen sink");
  const faucetCost = getCostByDescription("Kitchen faucet");

  if (sinkCost) {
    items.push(
      createLineItem(
        `${roomName} - Sink`,
        "Plumbing",
        1,
        "EA",
        sinkCost,
        location,
        0.9
      )
    );
  }
  if (faucetCost) {
    items.push(
      createLineItem(
        `${roomName} - Faucet`,
        "Plumbing",
        1,
        "EA",
        faucetCost,
        location,
        0.88
      )
    );
  }

  return items;
}

/**
 * Helper: Get bathroom plumbing fixtures.
 */
function getBathroomPlumbing(roomName: string, location: string): LineItem[] {
  const items: LineItem[] = [];

  const toiletCost = getCostByDescription("Toilet, standard");
  const vanityCost = getCostByDescription("Bathroom vanity sink");
  const faucetCost = getCostByDescription("Bathroom faucet");
  const tubCost = getCostByDescription("Bathtub, acrylic");

  if (toiletCost) {
    items.push(
      createLineItem(
        `${roomName} - Toilet`,
        "Plumbing",
        1,
        "EA",
        toiletCost,
        location,
        0.92
      )
    );
  }
  if (vanityCost) {
    items.push(
      createLineItem(
        `${roomName} - Vanity Sink`,
        "Plumbing",
        1,
        "EA",
        vanityCost,
        location,
        0.9
      )
    );
  }
  if (faucetCost) {
    items.push(
      createLineItem(
        `${roomName} - Faucet`,
        "Plumbing",
        1,
        "EA",
        faucetCost,
        location,
        0.88
      )
    );
  }
  if (tubCost) {
    items.push(
      createLineItem(
        `${roomName} - Bathtub`,
        "Plumbing",
        1,
        "EA",
        tubCost,
        location,
        0.85
      )
    );
  }

  return items;
}

/**
 * Helper: Find cost item by description keyword.
 */
function getCostByDescription(keyword: string): CostItem | undefined {
  const results = searchCostItems(keyword);
  return results[0];
}

/**
 * Calibrate estimate toward reference-class benchmark ranges ($/SF).
 */
function applyBenchmarkCalibration(
  lineItems: LineItem[],
  extraction: ExtractionResult,
  location: string
) {
  const totalSF = extraction.rooms.reduce((sum, r) => sum + r.area_sf, 0)
  if (totalSF <= 0) return

  const subtotal = lineItems.reduce((sum, i) => sum + i.totalCost, 0)
  const currentPsf = subtotal / totalSF
  if (!Number.isFinite(currentPsf) || currentPsf <= 0) return

  const { minPsf, targetPsf, maxPsf } = getReferenceClassBand(location)
  let factor = 1

  if (currentPsf < minPsf) {
    factor = Math.min(1.6, targetPsf / currentPsf)
  } else if (currentPsf > maxPsf) {
    factor = Math.max(0.7, targetPsf / currentPsf)
  }

  if (Math.abs(factor - 1) < 0.01) return

  for (const item of lineItems) {
    if (item.source === 'manual') continue
    item.unitCost = Math.round(item.unitCost * factor * 100) / 100
    item.totalCost = Math.round(item.totalCost * factor * 100) / 100
    item.source = 'adjusted'
    item.needsReview = true
    item.reviewReason = `Reference-class calibration applied (${(factor * 100).toFixed(0)}%): benchmark guardrail for ${location}.`
    item.confidence = Math.min(item.confidence, 0.85)
  }
}

/**
 * Flag unusual category mixes against rough baseline percentages.
 */
function applyCategoryAnomalyFlags(lineItems: LineItem[]) {
  const subtotal = lineItems.reduce((sum, i) => sum + i.totalCost, 0)
  if (subtotal <= 0) return

  const byCategory = new Map<string, number>()
  for (const item of lineItems) {
    byCategory.set(item.category, (byCategory.get(item.category) || 0) + item.totalCost)
  }

  const baseline: Record<string, { min: number; max: number }> = {
    Concrete: { min: 0.05, max: 0.25 },
    Framing: { min: 0.12, max: 0.35 },
    Electrical: { min: 0.06, max: 0.18 },
    Plumbing: { min: 0.06, max: 0.18 },
    HVAC: { min: 0.07, max: 0.2 },
    Roofing: { min: 0.05, max: 0.16 },
  }

  for (const [category, total] of byCategory.entries()) {
    const bounds = baseline[category]
    if (!bounds) continue
    const share = total / subtotal
    if (share < bounds.min || share > bounds.max) {
      for (const item of lineItems) {
        if (item.category !== category) continue
        item.needsReview = true
        item.reviewReason = `Anomaly detected: ${category} share ${(share * 100).toFixed(1)}% outside expected ${(bounds.min * 100).toFixed(0)}-${(bounds.max * 100).toFixed(0)}%`
        item.confidence = Math.min(item.confidence, 0.8)
      }
    }
  }
}

/**
 * Add contingency based on overall uncertainty (confidence-driven risk).
 */
function applyRiskContingency(lineItems: LineItem[]) {
  const subtotal = lineItems.reduce((sum, i) => sum + i.totalCost, 0)
  if (subtotal <= 0) return

  const weightedConfidence =
    lineItems.reduce((sum, i) => sum + i.confidence * i.totalCost, 0) / subtotal
  const flaggedShare =
    lineItems.filter((i) => i.needsReview || i.confidence < 0.9).reduce((s, i) => s + i.totalCost, 0) /
    subtotal

  const contingencyPct = Math.min(0.2, Math.max(0.03, (1 - weightedConfidence) * 0.25 + flaggedShare * 0.08))
  const contingencyAmount = Math.round(subtotal * contingencyPct * 100) / 100

  lineItems.push({
    id: uuidv4(),
    category: 'Risk',
    description: `Confidence-adjusted contingency (${(contingencyPct * 100).toFixed(1)}%)`,
    quantity: 1,
    unit: 'EA',
    unitCost: contingencyAmount,
    totalCost: contingencyAmount,
    confidence: 1,
    source: 'adjusted',
    needsReview: false,
  })
}

function getReferenceClassBand(location: string) {
  if (/new york|san francisco|boston|seattle|dc/i.test(location)) {
    return { minPsf: 180, targetPsf: 240, maxPsf: 380 }
  }
  if (/midwest|indiana|ohio|kentucky/i.test(location)) {
    return { minPsf: 120, targetPsf: 175, maxPsf: 300 }
  }
  return { minPsf: 130, targetPsf: 190, maxPsf: 330 }
}

/**
 * Apply exclusion language rules like NIC / By Others.
 */
function applyExclusionRules(lineItems: LineItem[], extraction: ExtractionResult) {
  const exclusionPattern = /\b(NIC|Not in Contract|By Others|Future Phase|GC to Provide)\b/i
  const corpus = [...extraction.materials_noted, ...extraction.specs].join(' | ')
  const hasExclusion = exclusionPattern.test(corpus)
  if (!hasExclusion) return

  for (const item of lineItems) {
    if (/sidewalk|curb|concrete|earthwork|site/i.test(item.description + ' ' + item.category)) {
      item.unitCost = 0
      item.totalCost = 0
      item.source = 'adjusted'
      item.needsReview = true
      item.reviewReason = 'Excluded scope detected (NIC/By Others/Future Phase). Verify contract scope.'
      item.confidence = Math.min(item.confidence, 0.4)
    }
  }
}

/**
 * Inject synthetic audits (1 in 40) to prevent blind approvals.
 */
function applySyntheticAudit(lineItems: LineItem[]) {
  if (!lineItems.length) return
  const index = Math.floor(Math.random() * 40)
  if (index >= lineItems.length) return

  const target = lineItems[index]
  target.syntheticAudit = true
  target.needsReview = true
  target.reviewReason = 'Synthetic audit check: manually verify blueprint measurement before approval.'
  target.confidence = Math.min(target.confidence, 0.5)
}

/**
 * Helper: Create a line item with regional adjustment.
 */
function createLineItem(
  description: string,
  category: string,
  quantity: number,
  unit: string,
  costItem: CostItem,
  location: string,
  confidence: number
): LineItem {
  const adjustedUnitCost = applyRegionalAdjustment(
    costItem.totalCost,
    location
  );
  const totalCost = quantity * adjustedUnitCost;

  return {
    id: uuidv4(),
    category,
    description,
    quantity: Math.round(quantity * 100) / 100,
    unit,
    unitCost: Math.round(adjustedUnitCost * 100) / 100,
    totalCost: Math.round(totalCost * 100) / 100,
    confidence,
    source: "ai",
  };
}

/**
 * Cognitive Friction: 1-in-40 deliberate blank.
 * 
 * Deterministically blanks one line item to force human verification.
 * Only blanks items with totalCost >= $500 (small items not worth verifying).
 * Uses a hash of the first item's ID for deterministic selection.
 */
export function applyOneInFortyBlank(items: LineItem[]): void {
  if (items.length === 0) return;

  // Filter to items worth blanking (>= $500)
  const eligible = items.filter((i) => i.totalCost >= 500);
  if (eligible.length === 0) return;

  // Deterministic pick based on first item's id
  const seed = items[0].id || "default";
  let hash = 0;
  for (let i = 0; i < seed.length; i++) {
    hash = ((hash << 5) - hash + seed.charCodeAt(i)) | 0;
  }
  const eligibleIndex = Math.abs(hash) % eligible.length;
  const target = eligible[eligibleIndex];

  // Blank it
  target.totalCost = 0;
  target.unitCost = 0;
  target.requiresVerification = true;
  target.verificationHint = `This line item was intentionally blanked for verification. Please confirm the correct unit cost for "${target.description}" before submitting.`;
  target.needsReview = true;
  target.reviewReason = "Cognitive friction check — verify this line item before submitting";
  target.confidence = 0;
  target.source = "manual";
}

/**
 * Generate line items from a photo-detected scope.
 * Maps scope descriptions to categories and unit costs.
 */
export function generatePhotoScopeLineItems(
  scope: string,
  areaSqFt: number,
  lengthLf: number,
  location: string
): LineItem[] {
  const scopeLower = scope.toLowerCase();

  interface ScopeMapping {
    match: (s: string) => boolean;
    category: string;
    description: string;
    unitCost: number;
    unit: "SF" | "LF";
    useArea: boolean;
  }

  const mappings: ScopeMapping[] = [
    {
      match: (s) => /roof|shingle|asphalt/.test(s),
      category: "Roofing",
      description: "Roofing — asphalt shingle replacement (from site photo)",
      unitCost: 4.5,
      unit: "SF",
      useArea: true,
    },
    {
      match: (s) => /siding|vinyl/.test(s),
      category: "Exterior",
      description: "Siding replacement — vinyl (from site photo)",
      unitCost: 6.0,
      unit: "SF",
      useArea: true,
    },
    {
      match: (s) => /paint|repaint/.test(s),
      category: "Painting",
      description: "Exterior painting — prep and 2 coats (from site photo)",
      unitCost: 3.25,
      unit: "SF",
      useArea: true,
    },
    {
      match: (s) => /concrete|flatwork|driveway/.test(s),
      category: "Concrete",
      description: "Concrete flatwork — 4\" slab on grade (from site photo)",
      unitCost: 8.0,
      unit: "SF",
      useArea: true,
    },
    {
      match: (s) => /fence|fencing/.test(s),
      category: "Exterior",
      description: "Fence replacement — wood privacy (from site photo)",
      unitCost: 28.0,
      unit: "LF",
      useArea: false,
    },
  ];

  for (const mapping of mappings) {
    if (!mapping.match(scopeLower)) continue;

    const quantity = mapping.useArea ? areaSqFt : lengthLf;
    if (quantity <= 0) return [];

    const adjustedCost = applyRegionalAdjustment(mapping.unitCost, location);
    const totalCost = Math.round(quantity * adjustedCost * 100) / 100;

    return [
      {
        id: `photo-${Date.now()}-${Math.random().toString(36).slice(2, 6)}`,
        category: mapping.category,
        description: mapping.description,
        quantity,
        unit: mapping.unit,
        unitCost: adjustedCost,
        totalCost,
        confidence: 0.65, // Photos are inherently uncertain
        source: "ai",
      },
    ];
  }

  return [];
}
