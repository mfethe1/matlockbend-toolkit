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
import { persistEstimateRevisioned } from "../estimate-storage";
import { appendEstimateAgentEvent } from "../estimate-agent-events";
import { getLearnedUnitCost } from "./learning";
import { runProactiveValidation } from "./proactive";
import { getBLSPriceIndex, getAllMaterialIndexes } from "./connectors/bls-pricing";

// ── Tool Definitions (JSON Schema for Claude) ─────────────────────────────

export const TOOL_DEFINITIONS: Anthropic.Tool[] = [
  {
    name: "list_line_items",
    description:
      "List all line items with canonical line_item_id values. Call this before edit/remove actions if you need to target a specific item safely.",
    input_schema: {
      type: "object" as const,
      properties: {},
      required: [],
    },
  },
  {
    name: "resolve_line_item",
    description:
      "Resolve a user-provided reference (line_item_id, description, or legacy index) to a canonical line_item_id. Returns ambiguity errors when multiple items match.",
    input_schema: {
      type: "object" as const,
      properties: {
        line_item_id: {
          type: "string",
          description: "Canonical line item ID (preferred)",
        },
        item_description: {
          type: "string",
          description: "Description text to resolve to a canonical line_item_id",
        },
        item_index: {
          type: "number",
          description: "Legacy zero-based index fallback (deprecated; use line_item_id)",
        },
      },
      required: [],
    },
  },
  {
    name: "edit_line_item",
    description:
      "Edit a line item in the current estimate using line_item_id (preferred). Legacy description/index lookups are supported only as compatibility shims and are resolved to canonical IDs before mutation.",
    input_schema: {
      type: "object" as const,
      properties: {
        line_item_id: {
          type: "string",
          description: "Canonical line item ID to edit (preferred)",
        },
        item_index: {
          type: "number",
          description: "Legacy zero-based index fallback (deprecated; use line_item_id)",
        },
        item_description: {
          type: "string",
          description:
            "Legacy description lookup fallback (deprecated; use resolve_line_item then line_item_id)",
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
      "Remove a line item from the estimate using canonical line_item_id (preferred). Legacy description/index targeting is resolved first and rejected if ambiguous.",
    input_schema: {
      type: "object" as const,
      properties: {
        line_item_id: {
          type: "string",
          description: "Canonical line item ID to remove (preferred)",
        },
        item_index: { type: "number", description: "Legacy zero-based index fallback (deprecated)" },
        item_description: {
          type: "string",
          description: "Legacy description fallback (deprecated; may fail when ambiguous)",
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
    name: "save_estimate_revision",
    description:
      "Persist the current estimate as a saved revision. Use this after line item edits/removals so canonical IDs and totals are stored.",
    input_schema: {
      type: "object" as const,
      properties: {
        reason: {
          type: "string",
          description: "Optional revision note for audit context",
        },
      },
      required: [],
    },
  },
  {
    name: "save_estimate",
    description:
      "Legacy alias for save_estimate_revision. Saves the current state of the estimate to the database.",
    input_schema: {
      type: "object" as const,
      properties: {
        reason: {
          type: "string",
          description: "Optional revision note for audit context",
        },
      },
      required: [],
    },
  },
];

// ── Mutating Tool Metadata ────────────────────────────────────────────────

const MUTATING_TOOL_NAMES = new Set<string>([
  "edit_line_item",
  "add_line_item",
  "remove_line_item",
  "apply_markup",
  "apply_regional_pricing",
]);

export function isMutatingTool(toolName: string): boolean {
  return MUTATING_TOOL_NAMES.has(toolName);
}

// ── Tool Executor ──────────────────────────────────────────────────────────

export interface EstimateContext {
  estimateId: string;
  userId: string;
  data: any; // The full estimate object
  dirty: boolean; // Has been modified since last save
  revision?: number;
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
    // ── list_line_items ───────────────────────────────────────────────
    case "list_line_items": {
      const lineItemsForList = ensureLineItemIds(lineItems);

      if (lineItemsForList.length === 0) {
        return { result: "No line items in the estimate.", ctx };
      }

      const rows = lineItemsForList.map((item, index) =>
        `${index}. [${item.id}] ${item.description || "(no description)"} — ${item.quantity ?? 0} ${item.unit ?? "EA"} × $${Number(item.unitCost || 0).toLocaleString()} = $${Number(item.totalCost || 0).toLocaleString()}`
      );

      return {
        result: `Line items (${lineItemsForList.length}):\n${rows.join("\n")}`,
        ctx,
      };
    }

    // ── resolve_line_item ─────────────────────────────────────────────
    case "resolve_line_item": {
      const lineItemsForResolve = ensureLineItemIds(lineItems);
      const resolution = resolveLineItemReference(lineItemsForResolve, toolInput);

      if (!resolution.ok) {
        return { result: resolution.error, ctx };
      }

      const item = resolution.item;
      return {
        result: `✅ Resolved to line_item_id ${item.id} (index ${resolution.index}) via ${resolution.resolvedBy}: "${item.description}".`,
        ctx,
      };
    }

    // ── edit_line_item ────────────────────────────────────────────────
    case "edit_line_item": {
      const lineItemsForEdit = ensureLineItemIds(lineItems);
      const resolution = resolveLineItemReference(lineItemsForEdit, toolInput);
      if (!resolution.ok) {
        return { result: resolution.error, ctx };
      }

      const item = resolution.item;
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

      if (changes.length === 0) {
        return {
          result: `No editable fields provided for line_item_id ${item.id}.`,
          ctx,
        };
      }

      // Recalculate
      item.totalCost = Math.round(item.quantity * item.unitCost * 100) / 100;
      item.edited = true;
      item.source = "human";

      recalcTotals(ctx);
      ctx.dirty = true;

      const compatibilityNote = resolution.usedLegacyLookup
        ? " [compatibility lookup used; prefer line_item_id next time]"
        : "";

      return {
        result: `✅ Updated [${item.id}] "${item.description}": ${changes.join(", ")}. New total: $${item.totalCost.toLocaleString()}. Estimate total: $${ctx.data.total?.toLocaleString()}.${compatibilityNote}`,
        ctx,
      };
    }

    // ── add_line_item ────────────────────────────────────────────────
    case "add_line_item": {
      const lineItemsForAdd = ensureLineItemIds(lineItems);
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

      lineItemsForAdd.push(newItem);
      ctx.data.lineItems = lineItemsForAdd;
      recalcTotals(ctx);
      ctx.dirty = true;

      return {
        result: `✅ Added: "${newItem.description}" — ${newItem.quantity} ${newItem.unit} × $${newItem.unitCost} = $${newItem.totalCost.toLocaleString()}. Estimate total: $${ctx.data.total?.toLocaleString()}.`,
        ctx,
      };
    }

    // ── remove_line_item ─────────────────────────────────────────────
    case "remove_line_item": {
      const lineItemsForRemove = ensureLineItemIds(lineItems);
      const resolution = resolveLineItemReference(lineItemsForRemove, toolInput);
      if (!resolution.ok) {
        return { result: resolution.error, ctx };
      }

      const removed = lineItemsForRemove.splice(resolution.index, 1)[0];
      ctx.data.lineItems = lineItemsForRemove;
      recalcTotals(ctx);
      ctx.dirty = true;

      const compatibilityNote = resolution.usedLegacyLookup
        ? " [compatibility lookup used; prefer line_item_id next time]"
        : "";

      return {
        result: `✅ Removed [${removed.id}]: "${removed.description}" ($${removed.totalCost?.toLocaleString()}). Estimate total: $${ctx.data.total?.toLocaleString()}.${compatibilityNote}`,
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

    // ── save_estimate / save_estimate_revision ───────────────────────
    case "save_estimate":
    case "save_estimate_revision": {
      if (!ctx.dirty)
        return { result: "No changes to save.", ctx };

      const sourceTool = toolName === "save_estimate_revision"
        ? "agent.tool.save_estimate_revision"
        : "agent.tool.save_estimate";
      const expectedRevision = typeof ctx.revision === "number" ? ctx.revision : undefined;
      const saveResult = await persistEstimateRevisioned(ctx.data, ctx.userId, {
        expectedRevision,
      });

      if (saveResult.conflict) {
        await appendEstimateAgentEvent({
          estimateId: ctx.estimateId,
          actorUserId: ctx.userId,
          source: sourceTool,
          eventType: "estimate.agent.save_conflict",
          expectedRevision: expectedRevision ?? null,
          resultingRevision: saveResult.currentRevision ?? null,
          mutationSummary: {
            lineItemCount: lineItems.length,
            total: ctx.data?.total ?? null,
          },
        });

        return {
          result: `⚠️ Save blocked: estimate revision conflict (current revision ${saveResult.currentRevision ?? "unknown"}). Reload before retrying.`,
          ctx,
        };
      }

      if (!saveResult.ok) {
        return { result: `❌ Save failed: ${saveResult.error || "unknown error"}`, ctx };
      }

      ctx.dirty = false;
      ctx.revision = saveResult.revision;
      ctx.data.revision = saveResult.revision;

      await appendEstimateAgentEvent({
        estimateId: ctx.estimateId,
        actorUserId: ctx.userId,
        source: sourceTool,
        eventType: "estimate.agent.saved",
        expectedRevision: expectedRevision ?? null,
        resultingRevision: saveResult.revision,
        mutationSummary: {
          lineItemCount: lineItems.length,
          total: ctx.data?.total ?? null,
          storage: saveResult.storage,
          durable: saveResult.durable,
          reason: typeof toolInput.reason === "string" ? toolInput.reason : undefined,
        },
      });

      const reasonSuffix = typeof toolInput.reason === "string" && toolInput.reason.trim().length > 0
        ? ` Reason: ${toolInput.reason.trim()}.`
        : "";

      return {
        result: `✅ Estimate saved (rev ${saveResult.revision}). $${ctx.data.total?.toLocaleString()}, ${lineItems.length} items.${reasonSuffix}`,
        ctx,
      };
    }

    default:
      return { result: `Unknown tool: ${toolName}`, ctx };
  }
}

// ── Helpers ────────────────────────────────────────────────────────────────

interface LineItemResolutionSuccess {
  ok: true;
  item: any;
  index: number;
  resolvedBy: "line_item_id" | "item_index" | "item_description_exact" | "item_description_partial";
  usedLegacyLookup: boolean;
}

interface LineItemResolutionFailure {
  ok: false;
  error: string;
}

type LineItemResolution = LineItemResolutionSuccess | LineItemResolutionFailure;

function ensureLineItemIds(lineItems: any[]): any[] {
  for (const item of lineItems) {
    if (!item.id || typeof item.id !== "string" || item.id.trim().length === 0) {
      item.id = crypto.randomUUID();
    }
  }
  return lineItems;
}

function formatLineItemCandidate(item: any, index: number): string {
  return `${index}. [${item.id}] ${item.description || "(no description)"} — ${item.quantity ?? 0} ${item.unit ?? "EA"} @ $${Number(item.unitCost || 0).toLocaleString()}`;
}

function resolveLineItemReference(lineItems: any[], input: Record<string, any>): LineItemResolution {
  if (lineItems.length === 0) {
    return {
      ok: false,
      error: "❌ No line items are available to resolve.",
    };
  }

  const rawLineItemId = typeof input.line_item_id === "string" ? input.line_item_id.trim() : "";
  if (rawLineItemId) {
    const idx = lineItems.findIndex((i: any) => i.id === rawLineItemId);
    if (idx === -1) {
      return {
        ok: false,
        error: `❌ line_item_id "${rawLineItemId}" was not found. Call list_line_items to get valid IDs.`,
      };
    }

    return {
      ok: true,
      item: lineItems[idx],
      index: idx,
      resolvedBy: "line_item_id",
      usedLegacyLookup: false,
    };
  }

  if (Number.isInteger(input.item_index)) {
    const idx = Number(input.item_index);
    if (idx < 0 || idx >= lineItems.length) {
      return {
        ok: false,
        error: `❌ item_index ${idx} is out of range (0-${lineItems.length - 1}).`,
      };
    }

    return {
      ok: true,
      item: lineItems[idx],
      index: idx,
      resolvedBy: "item_index",
      usedLegacyLookup: true,
    };
  }

  if (typeof input.item_description === "string" && input.item_description.trim().length > 0) {
    const search = input.item_description.trim().toLowerCase();

    const exactMatches = lineItems
      .map((item, index) => ({ item, index }))
      .filter(({ item }) => String(item.description || "").trim().toLowerCase() === search);

    if (exactMatches.length === 1) {
      return {
        ok: true,
        item: exactMatches[0].item,
        index: exactMatches[0].index,
        resolvedBy: "item_description_exact",
        usedLegacyLookup: true,
      };
    }

    if (exactMatches.length > 1) {
      const candidates = exactMatches.map(({ item, index }) => formatLineItemCandidate(item, index)).join("\n");
      return {
        ok: false,
        error: `❌ Multiple exact matches found for "${input.item_description}". Resolve with line_item_id.\n${candidates}`,
      };
    }

    const partialMatches = lineItems
      .map((item, index) => ({ item, index }))
      .filter(({ item }) => String(item.description || "").toLowerCase().includes(search));

    if (partialMatches.length === 1) {
      return {
        ok: true,
        item: partialMatches[0].item,
        index: partialMatches[0].index,
        resolvedBy: "item_description_partial",
        usedLegacyLookup: true,
      };
    }

    if (partialMatches.length > 1) {
      const candidates = partialMatches.map(({ item, index }) => formatLineItemCandidate(item, index)).join("\n");
      return {
        ok: false,
        error: `❌ item_description "${input.item_description}" is ambiguous (${partialMatches.length} matches). Resolve with line_item_id.\n${candidates}`,
      };
    }

    return {
      ok: false,
      error: `❌ No line item matches "${input.item_description}". Call list_line_items to inspect valid IDs and descriptions.`,
    };
  }

  return {
    ok: false,
    error: "❌ Missing line item reference. Provide line_item_id (preferred), or use resolve_line_item first.",
  };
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
