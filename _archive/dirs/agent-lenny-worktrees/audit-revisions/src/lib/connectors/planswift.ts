/**
 * PlanSwift Integration Connector
 *
 * Handles import/export of takeoff data between BuildBid and PlanSwift.
 *
 * PlanSwift supports:
 * - Excel/CSV export from the Estimating tab (customizable columns)
 * - Export by Page plugin (fixed columns: Page, Item, ItemNumber, Value, Units, Color)
 * - Excel templates (.xltx) with linked cells
 * - OLE Automation / Scripting API (desktop only)
 *
 * BuildBid integration points:
 * 1. IMPORT: Parse PlanSwift CSV/Excel exports → seed BuildBid estimate line items
 * 2. EXPORT: Convert BuildBid estimate → PlanSwift-compatible CSV for re-import
 */

import type { LineItem } from "@/types/estimate";

// ─── PlanSwift Export Formats ─────────────────────────────────────────────────

/** PlanSwift "Export by Page" fixed-column format */
export interface PlanSwiftPageExportRow {
  page: string;
  digitizerItem: string;
  itemNumber?: number;
  takeoffValue: number;
  units: string;
  color?: string;
}

/** PlanSwift Estimating tab export (flexible columns) */
export interface PlanSwiftEstimatingRow {
  itemName: string;
  quantity: number;
  units: string;
  description?: string;
  parentAssembly?: string;
  [key: string]: unknown; // user-defined columns
}

// ─── Unit Mapping ─────────────────────────────────────────────────────────────

const PLANSWIFT_UNIT_MAP: Record<string, string> = {
  "SF": "SF",
  "SqFt": "SF",
  "sq ft": "SF",
  "LF": "LF",
  "LinFt": "LF",
  "lin ft": "LF",
  "EA": "EA",
  "Each": "EA",
  "each": "EA",
  "CY": "CY",
  "Cu Yd": "CY",
  "CF": "CF",
  "Cu Ft": "CF",
  "SY": "SY",
  "Sq Yd": "SY",
  "TN": "TN",
  "Ton": "TN",
  "LS": "LS",
  "Lump Sum": "LS",
  "VF": "VF",
  "Vert Ft": "VF",
  "GAL": "GAL",
  "Gallon": "GAL",
};

function normalizeUnit(raw: string): string {
  return PLANSWIFT_UNIT_MAP[raw] ?? PLANSWIFT_UNIT_MAP[raw.trim()] ?? raw.toUpperCase();
}

// ─── CSI Division Detection ───────────────────────────────────────────────────

const CSI_KEYWORD_MAP: Record<string, string> = {
  "concrete": "Concrete",
  "slab": "Concrete",
  "footing": "Concrete",
  "foundation": "Concrete",
  "masonry": "Masonry",
  "brick": "Masonry",
  "block": "Masonry",
  "steel": "Metals",
  "structural steel": "Metals",
  "framing": "Wood & Plastics",
  "lumber": "Wood & Plastics",
  "wood": "Wood & Plastics",
  "roofing": "Thermal & Moisture",
  "insulation": "Thermal & Moisture",
  "waterproof": "Thermal & Moisture",
  "door": "Doors & Windows",
  "window": "Doors & Windows",
  "glazing": "Doors & Windows",
  "drywall": "Finishes",
  "paint": "Finishes",
  "tile": "Finishes",
  "flooring": "Finishes",
  "carpet": "Finishes",
  "plumbing": "Plumbing",
  "pipe": "Plumbing",
  "hvac": "HVAC",
  "duct": "HVAC",
  "mechanical": "HVAC",
  "electrical": "Electrical",
  "wiring": "Electrical",
  "conduit": "Electrical",
  "panel": "Electrical",
  "excavation": "Earthwork",
  "grading": "Earthwork",
  "backfill": "Earthwork",
  "demolition": "Demolition",
  "demo": "Demolition",
  "sewer": "Utilities",
  "water main": "Utilities",
  "storm": "Utilities",
  "manhole": "Utilities",
  "paving": "Paving",
  "asphalt": "Paving",
  "curb": "Paving",
  "sidewalk": "Paving",
  "landscap": "Landscaping",
  "sod": "Landscaping",
  "tree": "Landscaping",
  "erosion": "Site Work",
  "silt fence": "Site Work",
  "mobilization": "General Conditions",
  "bond": "General Conditions",
  "permit": "General Conditions",
  "traffic control": "General Conditions",
};

function detectCategory(itemName: string): string {
  const lower = itemName.toLowerCase();
  for (const [keyword, category] of Object.entries(CSI_KEYWORD_MAP)) {
    if (lower.includes(keyword)) return category;
  }
  return "General";
}

// ─── IMPORT: PlanSwift → BuildBid ─────────────────────────────────────────────

/**
 * Parse a PlanSwift "Export by Page" CSV string into BuildBid line items.
 * Fixed columns: Page, Digitizer Item, [Item Number], Takeoff Value, Units, Color
 */
export function parsePlanSwiftPageExport(csvContent: string): Partial<LineItem>[] {
  const lines = csvContent.trim().split("\n");
  if (lines.length < 2) return [];

  const headers = lines[0].split(",").map((h) => h.trim().toLowerCase());
  const pageIdx = headers.findIndex((h) => h.includes("page"));
  const itemIdx = headers.findIndex((h) => h.includes("digitizer") || h.includes("item name"));
  const valueIdx = headers.findIndex((h) => h.includes("takeoff") || h.includes("value"));
  const unitIdx = headers.findIndex((h) => h.includes("unit"));

  // Fallback to positional if header detection fails
  const pI = pageIdx >= 0 ? pageIdx : 0;
  const iI = itemIdx >= 0 ? itemIdx : 1;
  const vI = valueIdx >= 0 ? valueIdx : 3;
  const uI = unitIdx >= 0 ? unitIdx : 4;

  return lines.slice(1).map((line, idx) => {
    const cols = parseCSVLine(line);

    const page = cols[pI]?.trim() ?? "";
    const item = cols[iI]?.trim() ?? `Item ${idx + 1}`;
    const value = parseFloat(cols[vI] ?? "0");
    const units = cols[uI]?.trim() ?? "EA";

    return {
      id: `ps-import-${idx}`,
      category: detectCategory(item),
      description: `${item}${page ? ` (${page})` : ""}`,
      quantity: isNaN(value) ? 0 : value,
      unit: normalizeUnit(units),
      unitCost: 0, // User must price or use BuildBid's pricing engine
      totalCost: 0,
      confidence: 0.85, // PlanSwift takeoffs are manual = high confidence on quantities
      source: "planswift-import" as const,
    };
  }).filter((li) => li.quantity > 0);
}

/**
 * Parse a PlanSwift Estimating tab CSV export (flexible columns).
 * Attempts to detect columns by header names.
 */
export function parsePlanSwiftEstimatingExport(csvContent: string): Partial<LineItem>[] {
  const lines = csvContent.trim().split("\n");
  if (lines.length < 2) return [];

  const headers = lines[0].split(",").map((h) => h.trim().toLowerCase());

  // Try to detect column indices
  const nameCol = headers.findIndex((h) => h.includes("item") || h.includes("name") || h.includes("description"));
  const qtyCol = headers.findIndex((h) => h.includes("quantity") || h.includes("qty") || h.includes("value") || h.includes("takeoff"));
  const unitCol = headers.findIndex((h) => h.includes("unit"));
  const categoryCol = headers.findIndex((h) => h.includes("assembly") || h.includes("category") || h.includes("parent"));

  if (nameCol === -1 || qtyCol === -1) {
    console.warn("[PlanSwift Import] Could not detect required columns (item name, quantity)");
    return [];
  }

  return lines.slice(1).map((line, idx) => {
    const cols = parseCSVLine(line);
    const name = cols[nameCol]?.trim() ?? `Item ${idx + 1}`;
    const qty = parseFloat(cols[qtyCol] ?? "0");
    const unit = unitCol >= 0 ? cols[unitCol]?.trim() ?? "EA" : "EA";
    const category = categoryCol >= 0 ? cols[categoryCol]?.trim() : undefined;

    return {
      id: `ps-est-${idx}`,
      category: category || detectCategory(name),
      description: name,
      quantity: isNaN(qty) ? 0 : qty,
      unit: normalizeUnit(unit),
      unitCost: 0,
      totalCost: 0,
      confidence: 0.90,
      source: "planswift-import" as const,
    };
  }).filter((li) => li.quantity > 0);
}

// ─── EXPORT: BuildBid → PlanSwift ─────────────────────────────────────────────

/**
 * Export BuildBid line items to PlanSwift-compatible CSV format.
 * Uses the "Export by Page" column structure for maximum compatibility.
 */
export function exportToPlanSwiftCSV(lineItems: LineItem[], projectName?: string): string {
  const header = "Page,Digitizer Item,Item Number,Takeoff Value,Units,Color";
  const rows = lineItems.map((li, idx) => {
    const page = projectName ?? "BuildBid Export";
    const item = li.description.replace(/,/g, " ");
    const value = li.quantity;
    const units = li.unit;
    return `"${page}","${item}",${idx + 1},${value},"${units}",""`;
  });

  return [header, ...rows].join("\n");
}

/**
 * Export BuildBid line items to PlanSwift Estimating tab format (richer data).
 */
export function exportToPlanSwiftEstimatingCSV(lineItems: LineItem[], projectName?: string): string {
  const header = "Category,Item Name,Quantity,Units,Unit Cost,Total Cost,Confidence,Source";
  const rows = lineItems.map((li) => {
    return [
      `"${li.category}"`,
      `"${li.description.replace(/,/g, " ")}"`,
      li.quantity,
      `"${li.unit}"`,
      li.unitCost.toFixed(2),
      li.totalCost.toFixed(2),
      `${Math.round((li.confidence ?? 0.5) * 100)}%`,
      `"${projectName ?? "BuildBid"}"`,
    ].join(",");
  });

  return [header, ...rows].join("\n");
}

// ─── Utilities ────────────────────────────────────────────────────────────────

/** Simple CSV line parser that handles quoted fields */
function parseCSVLine(line: string): string[] {
  const result: string[] = [];
  let current = "";
  let inQuotes = false;

  for (const char of line) {
    if (char === '"') {
      inQuotes = !inQuotes;
    } else if (char === "," && !inQuotes) {
      result.push(current);
      current = "";
    } else {
      current += char;
    }
  }
  result.push(current);
  return result;
}

// ─── Auto-Detect Import Format ────────────────────────────────────────────────

export type PlanSwiftFormat = "page-export" | "estimating-export" | "unknown";

export function detectPlanSwiftFormat(csvContent: string): PlanSwiftFormat {
  const firstLine = csvContent.split("\n")[0]?.toLowerCase() ?? "";

  if (firstLine.includes("page") && firstLine.includes("digitizer")) {
    return "page-export";
  }
  if (firstLine.includes("item") && (firstLine.includes("quantity") || firstLine.includes("takeoff"))) {
    return "estimating-export";
  }
  return "unknown";
}

export function importPlanSwiftCSV(csvContent: string): Partial<LineItem>[] {
  const format = detectPlanSwiftFormat(csvContent);

  switch (format) {
    case "page-export":
      return parsePlanSwiftPageExport(csvContent);
    case "estimating-export":
      return parsePlanSwiftEstimatingExport(csvContent);
    default:
      console.warn("[PlanSwift Import] Unknown CSV format — attempting estimating parser");
      return parsePlanSwiftEstimatingExport(csvContent);
  }
}
