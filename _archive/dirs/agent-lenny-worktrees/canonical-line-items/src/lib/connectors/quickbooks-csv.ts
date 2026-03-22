/**
 * QuickBooks CSV Import Parser
 *
 * Handles offline CSV exports from QuickBooks (Products and Services list).
 * QBO exports items as CSV with columns like:
 * Name, SKU, Type, Sales Description, Sales Price, Cost, Qty on Hand, ...
 */

import type { LineItem } from "@/types/estimate";

interface QBOCSVRow {
  name: string;
  sku: string;
  type: string;
  description: string;
  salesPrice: number;
  cost: number;
  qtyOnHand: number;
}

/**
 * Parse a QuickBooks Products & Services CSV export into BuildBid line items.
 */
export function parseQuickBooksItemCSV(csvContent: string): Partial<LineItem>[] {
  const lines = csvContent.trim().split("\n");
  if (lines.length < 2) return [];

  const headers = lines[0].split(",").map((h) => h.trim().toLowerCase().replace(/['"]/g, ""));

  const nameIdx = headers.findIndex((h) => h === "name" || h === "product/service");
  const skuIdx = headers.findIndex((h) => h === "sku");
  const typeIdx = headers.findIndex((h) => h === "type");
  const descIdx = headers.findIndex((h) => h.includes("description") || h.includes("desc"));
  const priceIdx = headers.findIndex((h) => h.includes("sales price") || h.includes("rate") || h === "price");
  const costIdx = headers.findIndex((h) => h === "cost" || h.includes("purchase cost"));
  const qtyIdx = headers.findIndex((h) => h.includes("qty") || h.includes("quantity"));

  const rows: QBOCSVRow[] = lines.slice(1).map((line) => {
    const cols = parseCSVLine(line);
    return {
      name: nameIdx >= 0 ? cols[nameIdx]?.trim().replace(/^['"]|['"]$/g, "") ?? "" : "",
      sku: skuIdx >= 0 ? cols[skuIdx]?.trim() ?? "" : "",
      type: typeIdx >= 0 ? cols[typeIdx]?.trim() ?? "" : "",
      description: descIdx >= 0 ? cols[descIdx]?.trim().replace(/^['"]|['"]$/g, "") ?? "" : "",
      salesPrice: priceIdx >= 0 ? parseFloat(cols[priceIdx]?.replace(/[$,]/g, "") ?? "0") || 0 : 0,
      cost: costIdx >= 0 ? parseFloat(cols[costIdx]?.replace(/[$,]/g, "") ?? "0") || 0 : 0,
      qtyOnHand: qtyIdx >= 0 ? parseFloat(cols[qtyIdx]?.replace(/,/g, "") ?? "0") || 0 : 0,
    };
  }).filter((row) => row.name && (row.salesPrice > 0 || row.cost > 0));

  return rows.map((row, idx) => {
    const unitCost = row.salesPrice || row.cost;
    return {
      id: `qbo-csv-${idx}`,
      category: detectCategory(row.name, row.description),
      description: row.description || row.name,
      quantity: row.qtyOnHand || 1,
      unit: "EA",
      unitCost,
      totalCost: unitCost * (row.qtyOnHand || 1),
      confidence: 0.9,
      source: "quickbooks-import" as const,
      costCode: row.sku || undefined,
      notes: row.type ? `QBO Type: ${row.type}` : undefined,
    };
  });
}

function detectCategory(name: string, description: string): string {
  const combined = `${name} ${description}`.toLowerCase();

  const map: Record<string, string> = {
    "concrete": "Concrete",
    "masonry": "Masonry",
    "steel": "Metals",
    "metal": "Metals",
    "framing": "Wood, Plastics & Composites",
    "lumber": "Wood, Plastics & Composites",
    "insulation": "Thermal & Moisture",
    "roofing": "Thermal & Moisture",
    "door": "Openings",
    "window": "Openings",
    "drywall": "Finishes",
    "paint": "Finishes",
    "tile": "Finishes",
    "floor": "Finishes",
    "plumbing": "Plumbing",
    "pipe": "Plumbing",
    "hvac": "HVAC",
    "duct": "HVAC",
    "electric": "Electrical",
    "wiring": "Electrical",
    "excavat": "Earthwork",
    "demoli": "Demolition",
    "fire": "Fire Protection",
    "sprinkler": "Fire Protection",
  };

  for (const [keyword, category] of Object.entries(map)) {
    if (combined.includes(keyword)) return category;
  }
  return "General";
}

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
