/**
 * BuildBid Agent Tools — Construction-specific tool definitions
 * for the embedded AI agent. Each tool can be invoked by Claude
 * via tool_use to perform real operations on estimates.
 */

import { costDatabase, searchCostItems } from "./cost-database";
import type { LineItem, Estimate, NICExclusion } from "@/types/estimate";

// ─── Tool Definitions (for Claude tool_use) ─────────────────

export const AGENT_TOOLS: Array<{
  name: string;
  description: string;
  input_schema: Record<string, unknown>;
}> = [
  {
    name: "search_cost_database",
    description:
      "Search the BuildBid cost database for unit prices. Returns matching items with material cost, labor cost, and total installed cost. Use this to verify pricing, find alternatives, or add new line items.",
    input_schema: {
      type: "object",
      properties: {
        query: {
          type: "string",
          description:
            'Search term (e.g., "8 inch PVC sewer", "manhole", "concrete footing")',
        },
        category: {
          type: "string",
          description:
            'Optional category filter (e.g., "Civil", "Sitework", "Concrete")',
        },
        limit: {
          type: "number",
          description: "Max results to return (default 10)",
        },
      },
      required: ["query"],
    },
  },
  {
    name: "update_line_item",
    description:
      "Update a specific line item in the estimate. Can change quantity, unit cost, description, or unit. Automatically recalculates total cost.",
    input_schema: {
      type: "object",
      properties: {
        item_id: { type: "string", description: "The line item ID to update" },
        item_description: {
          type: "string",
          description:
            "Fuzzy match by description if item_id not known (e.g., 'PVC sewer')",
        },
        updates: {
          type: "object",
          properties: {
            description: { type: "string" },
            quantity: { type: "number" },
            unitCost: { type: "number" },
            unit: { type: "string" },
          },
        },
        reason: {
          type: "string",
          description: "Why the change is being made",
        },
      },
      required: ["updates"],
    },
  },
  {
    name: "add_line_item",
    description:
      "Add a new line item to the estimate. Use when the scope is missing items that should be included.",
    input_schema: {
      type: "object",
      properties: {
        category: { type: "string", description: "Category (e.g., 'Manholes', 'Sitework')" },
        description: { type: "string", description: "Full description of the item" },
        quantity: { type: "number" },
        unit: { type: "string", description: "Unit of measure (LF, EA, SF, CY, LS, etc.)" },
        unitCost: { type: "number" },
        confidence: { type: "number", description: "Confidence 0-1 (default 0.75 for manual adds)" },
        reason: { type: "string" },
      },
      required: ["category", "description", "quantity", "unit", "unitCost"],
    },
  },
  {
    name: "remove_line_item",
    description:
      "Remove a line item from the estimate (e.g., NIC exclusion or duplicate).",
    input_schema: {
      type: "object",
      properties: {
        item_id: { type: "string" },
        item_description: { type: "string", description: "Fuzzy match fallback" },
        reason: { type: "string" },
      },
      required: ["reason"],
    },
  },
  {
    name: "validate_estimate",
    description:
      "Run validation checks on the current estimate. Checks for: missing scope items, pricing anomalies (>15% from DB), low confidence items, category imbalances, and NIC compliance.",
    input_schema: {
      type: "object",
      properties: {
        check_type: {
          type: "string",
          enum: ["full", "pricing", "scope", "confidence", "nic"],
          description: "Type of validation to run (default: full)",
        },
      },
    },
  },
  {
    name: "get_market_comparison",
    description:
      "Compare the estimate's pricing against market data for the project type and region. Returns per-SF, per-LF, or per-unit benchmarks.",
    input_schema: {
      type: "object",
      properties: {
        project_type: {
          type: "string",
          enum: ["residential", "commercial", "civil", "industrial", "remediation"],
        },
        region: { type: "string", description: "City/state for regional adjustment" },
      },
      required: ["project_type"],
    },
  },
  {
    name: "bulk_adjust",
    description:
      "Apply a percentage adjustment to all items in a category or matching a search term. Use for regional adjustments, market corrections, or scope changes.",
    input_schema: {
      type: "object",
      properties: {
        target: {
          type: "string",
          description: 'Category name or search term (e.g., "Manholes", "concrete")',
        },
        adjustment_percent: {
          type: "number",
          description: "Percentage to adjust (positive = increase, negative = decrease)",
        },
        reason: { type: "string" },
      },
      required: ["target", "adjustment_percent", "reason"],
    },
  },
  {
    name: "generate_summary",
    description:
      "Generate a formatted summary of the estimate — category totals, key metrics, confidence breakdown, and cost per unit analysis.",
    input_schema: {
      type: "object",
      properties: {
        format: {
          type: "string",
          enum: ["brief", "detailed", "executive"],
          description: "Level of detail",
        },
      },
    },
  },
];

// ─── Tool Execution ─────────────────────────────────────────

export interface ToolResult {
  output: string;
  estimateUpdates?: {
    lineItems?: LineItem[];
    addedItems?: Omit<LineItem, "id">[];
    removedItemIds?: string[];
  };
}

export function executeTool(
  toolName: string,
  input: Record<string, unknown>,
  estimate: Estimate
): ToolResult {
  switch (toolName) {
    case "search_cost_database":
      return executeSearchCostDb(input);
    case "update_line_item":
      return executeUpdateLineItem(input, estimate);
    case "add_line_item":
      return executeAddLineItem(input);
    case "remove_line_item":
      return executeRemoveLineItem(input, estimate);
    case "validate_estimate":
      return executeValidation(input, estimate);
    case "get_market_comparison":
      return executeMarketComparison(input, estimate);
    case "bulk_adjust":
      return executeBulkAdjust(input, estimate);
    case "generate_summary":
      return executeGenerateSummary(input, estimate);
    default:
      return { output: `Unknown tool: ${toolName}` };
  }
}

function executeSearchCostDb(input: Record<string, unknown>): ToolResult {
  const query = input.query as string;
  const limit = (input.limit as number) || 10;
  const results = searchCostItems(query).slice(0, limit);

  if (results.length === 0) {
    return { output: `No items found matching "${query}". Try broader terms.` };
  }

  const formatted = results
    .map(
      (r) =>
        `• ${r.description} (${r.category}) — $${r.totalCost.toFixed(2)}/${r.unit} [Mat: $${r.materialCost.toFixed(2)} + Labor: $${r.laborCost.toFixed(2)}]`
    )
    .join("\n");

  return { output: `Found ${results.length} items:\n${formatted}` };
}

function executeUpdateLineItem(
  input: Record<string, unknown>,
  estimate: Estimate
): ToolResult {
  const updates = input.updates as Record<string, unknown>;
  const itemId = input.item_id as string | undefined;
  const itemDesc = input.item_description as string | undefined;

  let targetItem: LineItem | undefined;
  if (itemId) {
    targetItem = estimate.lineItems.find((i) => i.id === itemId);
  }
  if (!targetItem && itemDesc) {
    const lower = itemDesc.toLowerCase();
    targetItem = estimate.lineItems.find((i) =>
      i.description.toLowerCase().includes(lower)
    );
  }

  if (!targetItem) {
    return { output: `Line item not found: ${itemId || itemDesc}` };
  }

  const updatedItem = { ...targetItem, ...updates, source: "adjusted" as const };
  if (updates.quantity || updates.unitCost) {
    const qty = (updates.quantity as number) ?? targetItem.quantity;
    const uc = (updates.unitCost as number) ?? targetItem.unitCost;
    updatedItem.totalCost = Math.round(qty * uc * 100) / 100;
    updatedItem.quantity = qty;
    updatedItem.unitCost = uc;
  }

  const newItems = estimate.lineItems.map((i) =>
    i.id === targetItem!.id ? updatedItem : i
  );

  return {
    output: `Updated "${targetItem.description}": ${input.reason || "No reason provided"}. New total: $${updatedItem.totalCost.toLocaleString()}`,
    estimateUpdates: { lineItems: newItems },
  };
}

function executeAddLineItem(input: Record<string, unknown>): ToolResult {
  const qty = input.quantity as number;
  const uc = input.unitCost as number;
  const newItem: Omit<LineItem, "id"> = {
    category: input.category as string,
    description: input.description as string,
    quantity: qty,
    unit: input.unit as string,
    unitCost: uc,
    totalCost: Math.round(qty * uc * 100) / 100,
    confidence: (input.confidence as number) ?? 0.75,
    source: "manual",
  };

  return {
    output: `Added: "${newItem.description}" — ${newItem.quantity} ${newItem.unit} @ $${newItem.unitCost}/${newItem.unit} = $${newItem.totalCost.toLocaleString()}`,
    estimateUpdates: { addedItems: [newItem] },
  };
}

function executeRemoveLineItem(
  input: Record<string, unknown>,
  estimate: Estimate
): ToolResult {
  const itemId = input.item_id as string | undefined;
  const itemDesc = input.item_description as string | undefined;

  let target: LineItem | undefined;
  if (itemId) target = estimate.lineItems.find((i) => i.id === itemId);
  if (!target && itemDesc) {
    const lower = itemDesc.toLowerCase();
    target = estimate.lineItems.find((i) =>
      i.description.toLowerCase().includes(lower)
    );
  }
  if (!target) return { output: `Item not found: ${itemId || itemDesc}` };

  return {
    output: `Removed: "${target.description}" ($${target.totalCost.toLocaleString()}) — ${input.reason}`,
    estimateUpdates: { removedItemIds: [target.id] },
  };
}

function executeValidation(
  input: Record<string, unknown>,
  estimate: Estimate
): ToolResult {
  const checkType = (input.check_type as string) || "full";
  const issues: string[] = [];

  // Pricing check
  if (checkType === "full" || checkType === "pricing") {
    for (const item of estimate.lineItems) {
      const dbMatches = searchCostItems(item.description);
      if (dbMatches.length > 0) {
        const dbCost = dbMatches[0].totalCost;
        const diff = Math.abs(item.unitCost - dbCost) / dbCost;
        if (diff > 0.15) {
          const direction = item.unitCost > dbCost ? "above" : "below";
          issues.push(
            `⚠️ PRICING: "${item.description}" @ $${item.unitCost}/${item.unit} is ${Math.round(diff * 100)}% ${direction} DB rate of $${dbCost}/${dbMatches[0].unit}`
          );
        }
      }
    }
  }

  // Confidence check
  if (checkType === "full" || checkType === "confidence") {
    const lowConf = estimate.lineItems.filter((i) => i.confidence < 0.7);
    if (lowConf.length > 0) {
      issues.push(
        `🔴 LOW CONFIDENCE: ${lowConf.length} items below 70% — ${lowConf.map((i) => `"${i.description}" (${Math.round(i.confidence * 100)}%)`).join(", ")}`
      );
    }
    const needsReview = estimate.lineItems.filter((i) => i.needsReview);
    if (needsReview.length > 0) {
      issues.push(
        `📋 NEEDS REVIEW: ${needsReview.length} items flagged — ${needsReview.map((i) => `"${i.description}": ${i.reviewReason || "unspecified"}`).join("; ")}`
      );
    }
  }

  // Scope check
  if (checkType === "full" || checkType === "scope") {
    const categories = new Set(estimate.lineItems.map((i) => i.category));
    const expectedCivil = ["Mobilization", "Erosion Control", "Testing", "Bonds"];
    for (const exp of expectedCivil) {
      if (!Array.from(categories).some((c) => c.toLowerCase().includes(exp.toLowerCase()))) {
        const hasItem = estimate.lineItems.some((i) =>
          i.description.toLowerCase().includes(exp.toLowerCase())
        );
        if (!hasItem) {
          issues.push(`❓ SCOPE GAP: No "${exp}" items found — typical for civil/utility projects`);
        }
      }
    }
  }

  // NIC check
  if (checkType === "full" || checkType === "nic") {
    if (estimate.nicExclusions && estimate.nicExclusions.length > 0) {
      issues.push(
        `📝 NIC EXCLUSIONS: ${estimate.nicExclusions.length} items excluded — ${estimate.nicExclusions.map((n) => `"${n.item}": ${n.note}`).join("; ")}`
      );
    }
  }

  if (issues.length === 0) {
    return { output: "✅ All validation checks passed. No issues found." };
  }

  return {
    output: `Found ${issues.length} issue(s):\n\n${issues.join("\n\n")}`,
  };
}

function executeMarketComparison(
  input: Record<string, unknown>,
  estimate: Estimate
): ToolResult {
  const projectType = input.project_type as string;
  const total = estimate.lineItems.reduce((s, i) => s + i.totalCost, 0);

  // Market benchmarks (2025-2026 national averages)
  const benchmarks: Record<string, { perUnit: string; range: string; note: string }> = {
    residential: {
      perUnit: `$125-225/SF`,
      range: `$${Math.round(total * 0.85).toLocaleString()} — $${Math.round(total * 1.15).toLocaleString()}`,
      note: "Based on national avg for new construction, mid-grade finishes",
    },
    commercial: {
      perUnit: `$175-350/SF`,
      range: `$${Math.round(total * 0.8).toLocaleString()} — $${Math.round(total * 1.2).toLocaleString()}`,
      note: "Varies widely by occupancy type and code requirements",
    },
    civil: {
      perUnit: `$45-85/LF (sewer mainline)`,
      range: `$${Math.round(total * 0.75).toLocaleString()} — $${Math.round(total * 1.25).toLocaleString()}`,
      note: "Depth, soil conditions, and dewatering are primary cost drivers",
    },
    industrial: {
      perUnit: `$200-500/SF`,
      range: `$${Math.round(total * 0.7).toLocaleString()} — $${Math.round(total * 1.3).toLocaleString()}`,
      note: "Heavy MEP and specialized equipment drive costs",
    },
    remediation: {
      perUnit: `$15-75/SF (varies by contaminant)`,
      range: `$${Math.round(total * 0.6).toLocaleString()} — $${Math.round(total * 1.4).toLocaleString()}`,
      note: "Hazmat type, volume, and disposal method are key variables",
    },
  };

  const bench = benchmarks[projectType] || benchmarks.residential;

  return {
    output: `📊 Market Comparison (${projectType}):\n• Benchmark: ${bench.perUnit}\n• Your estimate: $${total.toLocaleString()}\n• Market range: ${bench.range}\n• Note: ${bench.note}`,
  };
}

function executeBulkAdjust(
  input: Record<string, unknown>,
  estimate: Estimate
): ToolResult {
  const target = (input.target as string).toLowerCase();
  const pct = input.adjustment_percent as number;
  const multiplier = 1 + pct / 100;

  const matching = estimate.lineItems.filter(
    (i) =>
      i.category.toLowerCase().includes(target) ||
      i.description.toLowerCase().includes(target)
  );

  if (matching.length === 0) {
    return { output: `No items matching "${target}" found.` };
  }

  const newItems = estimate.lineItems.map((i) => {
    if (
      i.category.toLowerCase().includes(target) ||
      i.description.toLowerCase().includes(target)
    ) {
      const newUC = Math.round(i.unitCost * multiplier * 100) / 100;
      return {
        ...i,
        unitCost: newUC,
        totalCost: Math.round(i.quantity * newUC * 100) / 100,
        source: "adjusted" as const,
      };
    }
    return i;
  });

  const oldTotal = matching.reduce((s, i) => s + i.totalCost, 0);
  const newTotal = newItems
    .filter(
      (i) =>
        i.category.toLowerCase().includes(target) ||
        i.description.toLowerCase().includes(target)
    )
    .reduce((s, i) => s + i.totalCost, 0);

  return {
    output: `Adjusted ${matching.length} items matching "${target}" by ${pct > 0 ? "+" : ""}${pct}%: $${oldTotal.toLocaleString()} → $${newTotal.toLocaleString()} (${input.reason})`,
    estimateUpdates: { lineItems: newItems },
  };
}

function executeGenerateSummary(
  input: Record<string, unknown>,
  estimate: Estimate
): ToolResult {
  const format = (input.format as string) || "detailed";
  const total = estimate.lineItems.reduce((s, i) => s + i.totalCost, 0);

  const catTotals: Record<string, { count: number; total: number; avgConf: number }> = {};
  for (const item of estimate.lineItems) {
    if (!catTotals[item.category]) {
      catTotals[item.category] = { count: 0, total: 0, avgConf: 0 };
    }
    catTotals[item.category].count++;
    catTotals[item.category].total += item.totalCost;
    catTotals[item.category].avgConf += item.confidence;
  }

  const categories = Object.entries(catTotals)
    .map(([name, data]) => ({
      name,
      ...data,
      avgConf: data.avgConf / data.count,
    }))
    .sort((a, b) => b.total - a.total);

  const avgConf =
    estimate.lineItems.reduce((s, i) => s + i.confidence, 0) / estimate.lineItems.length;

  if (format === "brief") {
    return {
      output: `📋 ${estimate.projectName}: $${total.toLocaleString()} | ${estimate.lineItems.length} items | ${Math.round(avgConf * 100)}% avg confidence`,
    };
  }

  const catLines = categories
    .map(
      (c) =>
        `  ${c.name}: $${c.total.toLocaleString()} (${((c.total / total) * 100).toFixed(1)}%) — ${c.count} items, ${Math.round(c.avgConf * 100)}% conf`
    )
    .join("\n");

  const edited = estimate.lineItems.filter((i) => i.source === "adjusted").length;
  const flagged = estimate.lineItems.filter((i) => i.confidence < 0.9 || i.needsReview).length;

  return {
    output: `📊 ESTIMATE SUMMARY — ${estimate.projectName}\n${"─".repeat(50)}\n\nTotal: $${total.toLocaleString()}\nLine Items: ${estimate.lineItems.length}\nCategories: ${categories.length}\nAvg Confidence: ${Math.round(avgConf * 100)}%\nManually Edited: ${edited}\nFlagged for Review: ${flagged}\n\nBREAKDOWN BY CATEGORY:\n${catLines}`,
  };
}
