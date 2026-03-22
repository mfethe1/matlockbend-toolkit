/**
 * BuildBid Agent Tools — Construction-specific tool definitions
 * 
 * This is the equivalent of OpenClaw's skill system, but sandboxed
 * for construction estimation. No filesystem, no shell — only
 * Supabase, cost DB, and estimate engine access.
 */

import type Anthropic from "@anthropic-ai/sdk";
import { searchCostItems, type CostItem } from "../cost-database";
import { getRegionalMultiplier } from "../regional-pricing";
import { parseConcreteSpec, applyConcreteSpec } from "../spec-pricing";
import { adminDb } from "../db";
import { getLearnedUnitCost } from "./learning";
import { runProactiveValidation } from "./proactive";
import { getBLSPriceIndex, getAllMaterialIndexes } from "./connectors/bls-pricing";

// ── Tool Definitions (JSON Schema for Claude) ─────────────────────────────

export const TOOL_DEFINITIONS: Anthropic.Tool[] = [
  {
    name: "edit_line_item",
    description:
      "Edit a line item in the current estimate. Can change quantity, unit cost, description, or unit. Recalculates totalCost automatically. Use this when the user asks to change, adjust, update, or modify any line item.",
    input_schema: {
      type: "object" as const,
      properties: {
        item_index: {
          type: "number",
          description: "Zero-based index of the line item to edit",
        },
        item_description: {
          type: "string",
          description:
            "Partial match on description to find the item (alternative to index)",
        },
        quantity: { type: "number", description: "New quantity (optional)" },
        unit_cost: {
          type: "number",
          description: "New unit cost in dollars (optional)",
        },
        description: {
          type: "string",
          description: "New description text (optional)",
        },
        unit: { type: "string", description: "New unit (SF, LF, CY, EA, etc.) (optional)" },
      },
      required: [],
    },
  },
  {
    name: "add_line_item",
    description:
      "Add a new line item to the estimate. Use when the user wants to add scope, add a missing item, or include something new.",
    input_schema: {
      type: "object" as const,
      properties: {
        description: { type: "string", description: "Item description" },
        quantity: { type: "number", description: "Quantity" },
        unit: { type: "string", description: "Unit (SF, LF, CY, EA, SY, LS, etc.)" },
        unit_cost: { type: "number", description: "Unit cost in dollars" },
        category: { type: "string", description: "Category (e.g., Concrete, Earthwork, Utilities)" },
      },
      required: ["description", "quantity", "unit", "unit_cost"],
    },
  },
  {
    name: "remove_line_item",
    description:
      "Remove a line item from the estimate. Use when the user says to delete, remove, or exclude an item.",
    input_schema: {
      type: "object" as const,
      properties: {
        item_index: { type: "number", description: "Zero-based index" },
        item_description: {
          type: "string",
          description: "Partial match on description (alternative to index)",
        },
      },
      required: [],
    },
  },
  {
    name: "search_cost_database",
    description:
      "Search the internal cost database for current pricing on construction items. Returns material cost, labor cost, and total installed cost per unit. Use to validate pricing or find correct rates.",
    input_schema: {
      type: "object" as const,
      properties: {
        query: {
          type: "string",
          description:
            "Search term (e.g., 'concrete sidewalk', '8 inch sewer pipe', 'curb and gutter', 'mold remediation')",
        },
      },
      required: ["query"],
    },
  },
  {
    name: "validate_estimate",
    description:
      "Run a comprehensive validation check on the current estimate. Checks for: missing scope, pricing anomalies, quantity sanity, cross-item consistency, and confidence scores. Returns a list of issues and recommendations.",
    input_schema: {
      type: "object" as const,
      properties: {
        check_type: {
          type: "string",
          enum: ["full", "pricing", "quantities", "scope", "consistency"],
          description: "Type of validation to run (default: full)",
        },
      },
      required: [],
    },
  },
  {
    name: "apply_markup",
    description:
      "Change the markup percentage on the estimate. Recalculates the total.",
    input_schema: {
      type: "object" as const,
      properties: {
        markup_percent: {
          type: "number",
          description: "New markup percentage (e.g., 25 for 25%)",
        },
      },
      required: ["markup_percent"],
    },
  },
  {
    name: "apply_regional_pricing",
    description:
      "Adjust all unit costs by a regional multiplier for a specific city/market. NYC=1.48x, SF=1.42x, Indianapolis=0.98x, etc.",
    input_schema: {
      type: "object" as const,
      properties: {
        location: {
          type: "string",
          description: "City or market (e.g., 'Indianapolis, IN', 'New York, NY')",
        },
      },
      required: ["location"],
    },
  },
  {
    name: "get_estimate_summary",
    description:
      "Get a formatted summary of the current estimate including totals, line item count, confidence scores, and any warnings.",
    input_schema: {
      type: "object" as const,
      properties: {},
      required: [],
    },
  },
  {
    name: "compare_historical",
    description:
      "Compare the current estimate against historical bid data for similar project types. Returns how this bid compares to past won/lost bids.",
    input_schema: {
      type: "object" as const,
      properties: {
        project_type: {
          type: "string",
          description: "Project type (e.g., 'sanitary_sewer', 'concrete_civil', 'residential', 'commercial_sitework')",
        },
      },
      required: ["project_type"],
    },
  },
  {
    name: "generate_rfi",
    description:
      "Generate a professional RFI (Request for Information) email for a spec conflict or ambiguity found in the documents.",
    input_schema: {
      type: "object" as const,
      properties: {
        conflict_type: {
          type: "string",
          enum: ["SPEC_CONTRADICTION", "NIC_RISK", "MISSING_INFO", "QUANTITY_DISCREPANCY"],
          description: "Type of issue",
        },
        item_description: { type: "string", description: "The affected scope item" },
        details: { type: "string", description: "Specific details about the conflict" },
      },
      required: ["conflict_type", "item_description", "details"],
    },
  },
  {
    name: "scan_for_nic",
    description:
      "Scan text for NIC (Not In Contract) exclusionary language. Use when reviewing spec sheets, addenda, or scope descriptions for items that are excluded.",
    input_schema: {
      type: "object" as const,
      properties: {
        text: {
          type: "string",
          description: "Text to scan for exclusionary language",
        },
      },
      required: ["text"],
    },
  },
  {
    name: "get_learned_unit_cost",
    description:
      "Look up learned unit pricing from prior user corrections and bid outcomes for a similar item in a region/domain.",
    input_schema: {
      type: "object" as const,
      properties: {
        description: { type: "string", description: "Line item description to match" },
        region: { type: "string", description: "Region/city/state label (e.g., 'Indianapolis, IN')" },
        project_domain: { type: "string", description: "Project domain (residential, commercial, civil, etc.)" },
      },
      required: ["description"],
    },
  },
  {
    name: "run_proactive_validation",
    description:
      "Run the proactive estimate validator to detect missing scope, pricing anomalies, and risk before submission.",
    input_schema: {
      type: "object" as const,
      properties: {
        region: { type: "string", description: "Region for pricing checks" },
      },
      required: [],
    },
  },
  {
    name: "get_bls_pricing",
    description:
      "Fetch BLS Producer Price Index (PPI) data for construction material categories, including trend changes.",
    input_schema: {
      type: "object" as const,
      properties: {
        material: {
          type: "string",
          enum: [
            "concrete_ready_mix",
            "concrete_block",
            "steel_structural",
            "lumber_softwood",
            "pvc_pipe",
            "copper_wire",
            "asphalt_paving",
            "gypsum_drywall",
            "insulation",
            "roofing",
            "glass_flat",
            "electrical_wire",
          ],
          description: "Material category key for a single BLS index lookup",
        },
        all_materials: {
          type: "boolean",
          description: "If true, returns a snapshot for all supported materials",
        },
        years: {
          type: "number",
          description: "Lookback years for trend calculation (default 2)",
        },
      },
      required: [],
    },
  },
  {
    name: "save_estimate",
    description:
      "Save the current state of the estimate to the database. Call this after making changes to persist them.",
    input_schema: {
      type: "object" as const,
      properties: {},
      required: [],
    },
  },
];

// ── Tool Executor ──────────────────────────────────────────────────────────

export interface EstimateContext {
  estimateId: string;
  userId: string;
  data: any; // The full estimate object
  dirty: boolean; // Has been modified since last save
}

/**
 * Execute a tool call and return the result.
 * All mutations happen on the in-memory context.data — call save_estimate to persist.
 */
export async function executeTool(
  toolName: string,
  toolInput: Record<string, any>,
  ctx: EstimateContext
): Promise<{ result: string; ctx: EstimateContext }> {
  const lineItems: any[] = ctx.data?.lineItems || [];

  switch (toolName) {
    // ── edit_line_item ────────────────────────────────────────────────
    case "edit_line_item": {
      const idx = resolveItemIndex(lineItems, toolInput);
      if (idx === -1)
        return { result: `❌ Line item not found. There are ${lineItems.length} items (0-${lineItems.length - 1}).`, ctx };

      const item = lineItems[idx];
      const changes: string[] = [];

      if (toolInput.quantity !== undefined) {
        changes.push(`qty: ${item.quantity} → ${toolInput.quantity}`);
        item.quantity = toolInput.quantity;
      }
      if (toolInput.unit_cost !== undefined) {
        changes.push(`unit cost: $${item.unitCost} → $${toolInput.unit_cost}`);
        item.unitCost = toolInput.unit_cost;
      }
      if (toolInput.description !== undefined) {
        changes.push(`desc: "${item.description}" → "${toolInput.description}"`);
        item.description = toolInput.description;
      }
      if (toolInput.unit !== undefined) {
        changes.push(`unit: ${item.unit} → ${toolInput.unit}`);
        item.unit = toolInput.unit;
      }

      // Recalculate
      item.totalCost = Math.round(item.quantity * item.unitCost * 100) / 100;
      item.edited = true;
      item.source = "human";

      recalcTotals(ctx);
      ctx.dirty = true;

      return {
        result: `✅ Updated item #${idx} "${item.description}": ${changes.join(", ")}. New total: $${item.totalCost.toLocaleString()}. Estimate total: $${ctx.data.total?.toLocaleString()}.`,
        ctx,
      };
    }

    // ── add_line_item ────────────────────────────────────────────────
    case "add_line_item": {
      const newItem = {
        id: crypto.randomUUID(),
        category: toolInput.category || "General",
        description: toolInput.description,
        quantity: toolInput.quantity,
        unit: toolInput.unit,
        unitCost: toolInput.unit_cost,
        totalCost: Math.round(toolInput.quantity * toolInput.unit_cost * 100) / 100,
        confidence: 1.0,
        requiresVerification: false,
        source: "human",
        edited: false,
        flags: [],
      };

      lineItems.push(newItem);
      ctx.data.lineItems = lineItems;
      recalcTotals(ctx);
      ctx.dirty = true;

      return {
        result: `✅ Added: "${newItem.description}" — ${newItem.quantity} ${newItem.unit} × $${newItem.unitCost} = $${newItem.totalCost.toLocaleString()}. Estimate total: $${ctx.data.total?.toLocaleString()}.`,
        ctx,
      };
    }

    // ── remove_line_item ─────────────────────────────────────────────
    case "remove_line_item": {
      const idx = resolveItemIndex(lineItems, toolInput);
      if (idx === -1)
        return { result: `❌ Line item not found.`, ctx };

      const removed = lineItems.splice(idx, 1)[0];
      ctx.data.lineItems = lineItems;
      recalcTotals(ctx);
      ctx.dirty = true;

      return {
        result: `✅ Removed: "${removed.description}" ($${removed.totalCost?.toLocaleString()}). Estimate total: $${ctx.data.total?.toLocaleString()}.`,
        ctx,
      };
    }

    // ── search_cost_database ─────────────────────────────────────────
    case "search_cost_database": {
      const results = searchCostItems(toolInput.query);
      if (results.length === 0)
        return { result: `No items found for "${toolInput.query}". Try broader terms.`, ctx };

      const top = results.slice(0, 8);
      const formatted = top
        .map(
          (item: CostItem) =>
            `• ${item.description} — $${item.totalCost}/${item.unit} (material: $${item.materialCost}, labor: $${item.laborCost}) [${item.category}]`
        )
        .join("\n");

      return { result: `Found ${results.length} items:\n${formatted}`, ctx };
    }

    // ── validate_estimate ────────────────────────────────────────────
    case "validate_estimate": {
      const issues: string[] = [];
      const checkType = toolInput.check_type || "full";

      if (checkType === "full" || checkType === "pricing") {
        for (let i = 0; i < lineItems.length; i++) {
          const item = lineItems[i];
          // Check against cost DB
          const dbMatches = searchCostItems(item.description?.split(",")[0] || "");
          if (dbMatches.length > 0) {
            const dbPrice = dbMatches[0].totalCost;
            const deviation = Math.abs(item.unitCost - dbPrice) / dbPrice;
            if (deviation > 0.30) {
              issues.push(
                `⚠️ PRICING: Item #${i} "${item.description}" at $${item.unitCost}/${item.unit} deviates ${(deviation * 100).toFixed(0)}% from DB rate of $${dbPrice}/${dbMatches[0].unit}`
              );
            }
          }
          // Zero cost check
          if (item.unitCost === 0 || item.totalCost === 0) {
            issues.push(`🔴 ZERO COST: Item #${i} "${item.description}" has $0 cost`);
          }
        }
      }

      if (checkType === "full" || checkType === "quantities") {
        for (let i = 0; i < lineItems.length; i++) {
          const item = lineItems[i];
          if (item.quantity <= 0) {
            issues.push(`🔴 ZERO QTY: Item #${i} "${item.description}" has quantity ${item.quantity}`);
          }
          if (item.quantity > 100000 && item.unit !== "SF") {
            issues.push(`⚠️ HIGH QTY: Item #${i} "${item.description}" — ${item.quantity} ${item.unit} seems high`);
          }
        }
      }

      if (checkType === "full" || checkType === "scope") {
        if (lineItems.length < 3)
          issues.push("⚠️ SCOPE: Only " + lineItems.length + " line items — most projects need 8-20+");

        const hasFlags = lineItems.filter((i: any) => i.flags?.length > 0);
        for (const item of hasFlags) {
          for (const flag of item.flags) {
            issues.push(`🚩 FLAG: "${item.description}" has ${flag}`);
          }
        }

        // Check for missing common items
        const descs = lineItems.map((i: any) => i.description?.toLowerCase() || "").join(" ");
        if (descs.includes("concrete") && !descs.includes("mobilization") && !descs.includes("mob"))
          issues.push("⚠️ MISSING: No mobilization line item for concrete project");
        if (descs.includes("sewer") && !descs.includes("dewater"))
          issues.push("⚠️ MISSING: Sewer project without dewatering allowance");
        if (descs.includes("concrete") && !descs.includes("erosion") && !descs.includes("silt"))
          issues.push("⚠️ MISSING: No erosion control for site work");
      }

      if (checkType === "full" || checkType === "consistency") {
        // Check markup reasonableness
        const markup = ctx.data.markup || 0;
        if (markup < 10) issues.push("⚠️ LOW MARKUP: " + markup + "% is below typical minimum of 15%");
        if (markup > 40) issues.push("⚠️ HIGH MARKUP: " + markup + "% exceeds typical maximum of 35%");

        // Check total vs line items sum
        const sumLineItems = lineItems.reduce((s: number, i: any) => s + (i.totalCost || 0), 0);
        const expectedTotal = sumLineItems * (1 + (markup || 0) / 100);
        const totalDiff = Math.abs((ctx.data.total || 0) - expectedTotal);
        if (totalDiff > 100) {
          issues.push(
            `⚠️ TOTAL MISMATCH: Stated total $${ctx.data.total?.toLocaleString()} vs calculated $${Math.round(expectedTotal).toLocaleString()} (diff: $${Math.round(totalDiff).toLocaleString()})`
          );
        }
      }

      const confidence = ctx.data.confidence || 0;
      const summary = issues.length === 0
        ? `✅ All checks passed. ${lineItems.length} items, $${ctx.data.total?.toLocaleString()} total, ${(confidence * 100).toFixed(0)}% confidence.`
        : `Found ${issues.length} issue(s):\n${issues.join("\n")}`;

      return { result: summary, ctx };
    }

    // ── apply_markup ─────────────────────────────────────────────────
    case "apply_markup": {
      const oldMarkup = ctx.data.markup;
      ctx.data.markup = toolInput.markup_percent;
      recalcTotals(ctx);
      ctx.dirty = true;

      return {
        result: `✅ Markup changed: ${oldMarkup}% → ${toolInput.markup_percent}%. New total: $${ctx.data.total?.toLocaleString()}.`,
        ctx,
      };
    }

    // ── apply_regional_pricing ───────────────────────────────────────
    case "apply_regional_pricing": {
      const multiplier = getRegionalMultiplier(toolInput.location);
      if (multiplier === 1.0 && !toolInput.location?.toLowerCase().includes("national")) {
        return { result: `⚠️ "${toolInput.location}" not found in regional database. Using national average (1.0×). Known cities: NYC, Chicago, LA, SF, Indianapolis, Nashville, etc.`, ctx };
      }

      for (const item of lineItems) {
        item.unitCost = Math.round(item.unitCost * multiplier * 100) / 100;
        item.totalCost = Math.round(item.quantity * item.unitCost * 100) / 100;
      }
      recalcTotals(ctx);
      ctx.dirty = true;

      return {
        result: `✅ Applied ${toolInput.location} regional multiplier (${multiplier}×) to all ${lineItems.length} items. New total: $${ctx.data.total?.toLocaleString()}.`,
        ctx,
      };
    }

    // ── get_estimate_summary ─────────────────────────────────────────
    case "get_estimate_summary": {
      const subtotal = lineItems.reduce((s: number, i: any) => s + (i.totalCost || 0), 0);
      const aiItems = lineItems.filter((i: any) => i.source === "ai").length;
      const humanItems = lineItems.filter((i: any) => i.source === "human").length;
      const flaggedItems = lineItems.filter((i: any) => i.flags?.length > 0);
      const lowConfItems = lineItems.filter((i: any) => (i.confidence ?? 1) < 0.7);

      let summary = `📊 Estimate: ${ctx.data.projectName || "Untitled"}\n`;
      summary += `Total: $${ctx.data.total?.toLocaleString() || "0"} (subtotal: $${Math.round(subtotal).toLocaleString()} + ${ctx.data.markup || 0}% markup)\n`;
      summary += `Line items: ${lineItems.length} (${aiItems} AI-generated, ${humanItems} manually added)\n`;
      summary += `Confidence: ${((ctx.data.confidence || 0) * 100).toFixed(0)}%\n`;

      if (flaggedItems.length > 0)
        summary += `\n🚩 Flagged: ${flaggedItems.length} items have warnings`;
      if (lowConfItems.length > 0)
        summary += `\n⚠️ Low confidence: ${lowConfItems.length} items below 70%`;
      if (ctx.data.confidenceBreakdown) {
        const cb = ctx.data.confidenceBreakdown;
        summary += `\n\nConfidence breakdown: Qty ${cb.quantity}% | Pricing ${cb.pricing}% | Scope ${cb.scope}% | Overall ${cb.overall}%`;
      }

      return { result: summary, ctx };
    }

    // ── compare_historical ───────────────────────────────────────────
    case "compare_historical": {
      // Query Supabase for past bid outcomes
      const { data: outcomes } = await adminDb
        .from("bid_outcomes")
        .select("*")
        .eq("project_type", toolInput.project_type)
        .limit(20);

      if (!outcomes || outcomes.length === 0) {
        return {
          result: `No historical data for "${toolInput.project_type}" yet. Submit bid outcomes via the dashboard to build comparison data.`,
          ctx,
        };
      }

      const won = outcomes.filter((o: any) => o.outcome === "won");
      const lost = outcomes.filter((o: any) => o.outcome === "lost");
      const avgWon = won.length > 0
        ? won.reduce((s: number, o: any) => s + (o.awarded_price || 0), 0) / won.length
        : 0;

      let result = `Historical data for ${toolInput.project_type}:\n`;
      result += `• ${outcomes.length} past bids (${won.length} won, ${lost.length} lost)\n`;
      if (avgWon > 0) result += `• Average winning bid: $${Math.round(avgWon).toLocaleString()}\n`;
      result += `• Current estimate: $${ctx.data.total?.toLocaleString()}\n`;
      if (avgWon > 0) {
        const diff = ((ctx.data.total - avgWon) / avgWon) * 100;
        result += `• ${diff > 0 ? "Above" : "Below"} historical average by ${Math.abs(diff).toFixed(1)}%`;
      }

      return { result, ctx };
    }

    // ── generate_rfi ─────────────────────────────────────────────────
    case "generate_rfi": {
      const rfiNumber = `RFI-${Date.now().toString().slice(-6)}`;
      const body = generateRfiBody(toolInput.conflict_type, toolInput.item_description, toolInput.details, ctx.data.projectName);

      return {
        result: `📧 RFI Generated:\n\nRFI #: ${rfiNumber}\nSubject: ${toolInput.conflict_type} — ${toolInput.item_description}\n\n${body}\n\n[Copy this and send to the engineer/owner's rep]`,
        ctx,
      };
    }

    // ── scan_for_nic ─────────────────────────────────────────────────
    case "scan_for_nic": {
      const NIC_PATTERNS = [
        { pattern: /\bby others?\b/i, risk: "HIGH", label: "BY OTHERS" },
        { pattern: /\bNIC\b|not in contract/i, risk: "HIGH", label: "NIC" },
        { pattern: /\bfuture phase\b/i, risk: "HIGH", label: "FUTURE PHASE" },
        { pattern: /\bowner[\s-]furnished\b/i, risk: "MEDIUM", label: "OWNER FURNISHED" },
        { pattern: /\bexcluded?\b/i, risk: "HIGH", label: "EXCLUDED" },
        { pattern: /\ballowance\b/i, risk: "MEDIUM", label: "ALLOWANCE" },
        { pattern: /\bdeferred\b/i, risk: "MEDIUM", label: "DEFERRED" },
        { pattern: /\balternate\b/i, risk: "LOW", label: "ALTERNATE" },
      ];

      const findings: string[] = [];
      for (const p of NIC_PATTERNS) {
        if (p.pattern.test(toolInput.text)) {
          findings.push(`[${p.risk}] "${p.label}" found`);
        }
      }

      return {
        result: findings.length === 0
          ? "✅ No exclusionary language detected."
          : `Found ${findings.length} NIC indicator(s):\n${findings.join("\n")}`,
        ctx,
      };
    }

    // ── get_learned_unit_cost ───────────────────────────────────────
    case "get_learned_unit_cost": {
      const description = String(toolInput.description || "").trim();
      if (!description) {
        return { result: "❌ description is required.", ctx };
      }

      const region = String(toolInput.region || ctx.data?.location || "National Average");
      const projectDomain = String(toolInput.project_domain || ctx.data?.project_domain || "residential");
      const learned = await getLearnedUnitCost(description, region, projectDomain);

      if (!learned) {
        return {
          result: `No learned pricing found yet for "${description}" in ${region} (${projectDomain}).`,
          ctx,
        };
      }

      return {
        result: `Learned unit cost for "${description}": $${learned.cost} (confidence ${Math.round(learned.confidence * 100)}%, sample size ${learned.sampleSize}, region ${region}, domain ${projectDomain}).`,
        ctx,
      };
    }

    // ── run_proactive_validation ─────────────────────────────────────
    case "run_proactive_validation": {
      const region = String(toolInput.region || ctx.data?.location || "National Average");
      const report = await runProactiveValidation(ctx.data, region);
      return {
        result: JSON.stringify(report),
        ctx,
      };
    }

    // ── get_bls_pricing ──────────────────────────────────────────────
    case "get_bls_pricing": {
      const years = Number(toolInput.years || 2);
      if (toolInput.all_materials === true) {
        const all = await getAllMaterialIndexes();
        return { result: JSON.stringify({ materials: all }), ctx };
      }

      if (!toolInput.material) {
        return {
          result: 'Provide "material" for a single lookup or set "all_materials": true.',
          ctx,
        };
      }

      const bls = await getBLSPriceIndex(toolInput.material as any, years);
      if (!bls) {
        return { result: `No BLS data available for material "${toolInput.material}".`, ctx };
      }

      return {
        result: JSON.stringify({ material: toolInput.material, ...bls }),
        ctx,
      };
    }

    // ── save_estimate ────────────────────────────────────────────────
    case "save_estimate": {
      if (!ctx.dirty)
        return { result: "No changes to save.", ctx };

      const { error } = await adminDb
        .from("estimates")
        .update({
          data: ctx.data,
          updated_at: new Date().toISOString(),
        })
        .eq("id", ctx.estimateId);

      if (error) {
        return { result: `❌ Save failed: ${error.message}`, ctx };
      }

      ctx.dirty = false;
      return { result: `✅ Estimate saved. $${ctx.data.total?.toLocaleString()}, ${lineItems.length} items.`, ctx };
    }

    default:
      return { result: `Unknown tool: ${toolName}`, ctx };
  }
}

// ── Helpers ────────────────────────────────────────────────────────────────

function resolveItemIndex(lineItems: any[], input: Record<string, any>): number {
  if (input.item_index !== undefined && input.item_index >= 0 && input.item_index < lineItems.length) {
    return input.item_index;
  }
  if (input.item_description) {
    const search = input.item_description.toLowerCase();
    const idx = lineItems.findIndex((i: any) =>
      i.description?.toLowerCase().includes(search)
    );
    return idx;
  }
  return -1;
}

function recalcTotals(ctx: EstimateContext) {
  const lineItems = ctx.data?.lineItems || [];
  const subtotal = lineItems.reduce((s: number, i: any) => s + (i.totalCost || 0), 0);
  const markup = ctx.data.markup || 0;
  const markupAmount = subtotal * (markup / 100);
  ctx.data.subtotal = Math.round(subtotal * 100) / 100;
  ctx.data.total = Math.round((subtotal + markupAmount) * 100) / 100;
  ctx.data.totalCost = ctx.data.total;
}

function generateRfiBody(
  conflictType: string,
  itemDescription: string,
  details: string,
  projectName?: string
): string {
  return `To: Engineer of Record
From: [Contractor Name]
Project: ${projectName || "TBD"}
Date: ${new Date().toLocaleDateString()}

RE: ${conflictType.replace(/_/g, " ")} — ${itemDescription}

During our review of the bid documents, we identified the following ${conflictType === "SPEC_CONTRADICTION" ? "specification conflict" : conflictType === "NIC_RISK" ? "scope exclusion concern" : "discrepancy"}:

${details}

Please clarify the design intent so we can provide an accurate bid. This may affect our pricing for the referenced scope item.

We request a response by [DATE] to meet the bid deadline.

Respectfully,
[Contractor Name]
[License # / Contact Info]`;
}
